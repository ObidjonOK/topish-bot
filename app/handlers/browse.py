"""Anketalarni ko'rish (swipe) va shikoyat."""
from __future__ import annotations

from datetime import datetime, timezone

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    InputMediaPhoto,
    InputMediaVideo,
    Message,
    ReplyKeyboardRemove,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import repository as repo
from app.db.models import User
from app.keyboards import kb_browse, kb_main, kb_match_inline
from app.locales import LANGS, t
from app.services.matching import next_candidate
from app.states import Browse, Complain
from app.keyboards import kb_premium_inline
from app.utils.format import is_premium, profile_caption

router = Router(name="browse")

BROWSE_TEXTS = {LANGS[c].get("menu_browse", "") for c in LANGS}
BACK_TEXTS = {LANGS[c].get("back_to_menu", "") for c in LANGS}


# ─── Boshlash ────────────────────────────────────────────────────────────────

@router.message(F.text.in_(BROWSE_TEXTS))
async def start_browsing(
    msg: Message, state: FSMContext, bot: Bot, session: AsyncSession, lang: str
) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    if not user:
        return
    cur_lang = user.lang or lang
    if not user.is_active:
        await repo.set_field(session, user.tg_id, is_active=True)
        user.is_active = True
    await msg.answer(t("browse_started", cur_lang), reply_markup=kb_browse(cur_lang))
    await _send_next(bot, session, state, user, cur_lang)


@router.message(Browse.viewing, F.text.in_(BACK_TEXTS))
async def stop_browsing(msg: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await msg.answer(t("back_to_menu", lang), reply_markup=kb_main(lang))


async def _send_next(
    bot: Bot,
    session: AsyncSession,
    state: FSMContext,
    viewer: User,
    lang: str,
) -> None:
    cand = await next_candidate(session, viewer)
    if not cand:
        await state.clear()
        await bot.send_message(
            viewer.tg_id, t("no_more", lang), reply_markup=kb_main(lang)
        )
        return

    photos = await repo.get_photos(session, cand.tg_id)
    caption = profile_caption(cand, viewer=viewer, lang=lang)

    await state.set_state(Browse.viewing)
    await state.update_data(current=cand.tg_id)

    if not photos:
        await bot.send_message(viewer.tg_id, caption, reply_markup=kb_browse(lang))
        return
    if len(photos) == 1:
        p = photos[0]
        if p.media_type == "video":
            await bot.send_video(
                viewer.tg_id, p.file_id, caption=caption, reply_markup=kb_browse(lang)
            )
        else:
            await bot.send_photo(
                viewer.tg_id, p.file_id, caption=caption, reply_markup=kb_browse(lang)
            )
        return
    media = []
    for i, p in enumerate(photos):
        cap = caption if i == 0 else None
        if p.media_type == "video":
            media.append(InputMediaVideo(media=p.file_id, caption=cap))
        else:
            media.append(InputMediaPhoto(media=p.file_id, caption=cap))
    await bot.send_media_group(viewer.tg_id, media)
    # send_media_group reply_markup ni qo'llamaydi — alohida tugmalar
    await bot.send_message(viewer.tg_id, "—", reply_markup=kb_browse(lang))


# ─── Like / Dislike ──────────────────────────────────────────────────────────

@router.message(Browse.viewing, F.text.in_({"❤️", "👎"}))
async def react(
    msg: Message, state: FSMContext, bot: Bot, session: AsyncSession, lang: str
) -> None:
    data = await state.get_data()
    target = data.get("current")
    if not target:
        viewer = await repo.get_user(session, msg.from_user.id)
        if viewer:
            await _send_next(bot, session, state, viewer, lang)
        return

    kind = "like" if msg.text == "❤️" else "dislike"

    viewer = await repo.get_user(session, msg.from_user.id)
    if viewer is None:
        return

    cur_lang = viewer.lang or lang

    # Premium bo'lmasa kunlik limit
    if not is_premium(viewer):
        already = await repo.reactions_today(session, viewer.tg_id)
        if already >= settings.free_daily_views:
            from app.services.payments import get_products

            prices = {
                "week": settings.premium_price_week,
                "month": settings.premium_price_month,
                "boost": settings.premium_boost_price,
            }
            await msg.answer(
                t("daily_limit_reached", cur_lang, limit=settings.free_daily_views),
                reply_markup=kb_premium_inline(cur_lang, prices),
            )
            await state.clear()
            return

    await repo.add_reaction(session, viewer.tg_id, int(target), kind)

    if kind == "like" and await repo.has_mutual_like(session, viewer.tg_id, int(target)):
        await repo.create_match(session, viewer.tg_id, int(target))
        them = await repo.get_user(session, int(target))
        if them:
            them_lang = them.lang or lang
            them_photos = await repo.get_photos(session, them.tg_id)
            me_photos = await repo.get_photos(session, viewer.tg_id)
            try:
                first_them = them_photos[0] if them_photos else None
                if first_them:
                    sender = (
                        bot.send_photo
                        if first_them.media_type != "video"
                        else bot.send_video
                    )
                    await sender(
                        viewer.tg_id,
                        first_them.file_id,
                        caption=t("match_msg", lang, name=them.name),
                        reply_markup=kb_match_inline(them.tg_id, lang),
                    )
                else:
                    await bot.send_message(
                        viewer.tg_id,
                        t("match_msg", lang, name=them.name),
                        reply_markup=kb_match_inline(them.tg_id, lang),
                    )

                first_me = me_photos[0] if me_photos else None
                if first_me:
                    sender = (
                        bot.send_photo
                        if first_me.media_type != "video"
                        else bot.send_video
                    )
                    await sender(
                        them.tg_id,
                        first_me.file_id,
                        caption=t("match_msg", them_lang, name=viewer.name),
                        reply_markup=kb_match_inline(viewer.tg_id, them_lang),
                    )
                else:
                    await bot.send_message(
                        them.tg_id,
                        t("match_msg", them_lang, name=viewer.name),
                        reply_markup=kb_match_inline(viewer.tg_id, them_lang),
                    )
            except Exception:
                pass

    await _send_next(bot, session, state, viewer, lang)


# ─── Shikoyat ────────────────────────────────────────────────────────────────

@router.message(Browse.viewing, F.text == "🚫")
async def complain_start(msg: Message, state: FSMContext, lang: str) -> None:
    data = await state.get_data()
    target = data.get("current")
    if not target:
        return
    await state.set_state(Complain.reason)
    await state.update_data(complain_target=target)
    await msg.answer(t("complain_ask", lang), reply_markup=ReplyKeyboardRemove())


@router.message(Complain.reason, F.text)
async def complain_save(
    msg: Message, state: FSMContext, bot: Bot, session: AsyncSession, lang: str
) -> None:
    data = await state.get_data()
    target = data.get("complain_target")
    if not target:
        await state.clear()
        await msg.answer(t("welcome_back", lang), reply_markup=kb_main(lang))
        return
    reason = "" if (msg.text or "").strip() == "-" else (msg.text or "").strip()[:300]
    cid = await repo.add_complaint(session, msg.from_user.id, int(target), reason)
    await repo.add_reaction(session, msg.from_user.id, int(target), "dislike")

    text_admin = (
        f"🚨 Complaint #{cid}\n"
        f"From: <code>{msg.from_user.id}</code>\n"
        f"To: <code>{target}</code>\n"
        f"Reason: {reason or '—'}\n\n"
        f"Commands: /ban {target}  /skip {cid}  /show {target}"
    )
    for admin in settings.admin_ids:
        try:
            await bot.send_message(admin, text_admin)
        except Exception:
            pass

    await state.clear()
    await msg.answer(t("complain_thanks", lang), reply_markup=kb_main(lang))

    viewer = await repo.get_user(session, msg.from_user.id)
    if viewer:
        await _send_next(bot, session, state, viewer, lang)
