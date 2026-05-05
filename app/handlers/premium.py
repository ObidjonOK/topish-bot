"""Premium funksiyalar va to'lov."""
from __future__ import annotations

from datetime import datetime, timezone

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InputMediaPhoto,
    InputMediaVideo,
    Message,
    PreCheckoutQuery,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import repository as repo
from app.keyboards import kb_main, kb_premium_inline
from app.locales import LANGS, t
from app.services.payments import get_products, send_invoice
from app.utils.format import is_premium, profile_caption

router = Router(name="premium")

PREMIUM_TEXTS = {LANGS[c].get("menu_premium", "") for c in LANGS}


def _prices() -> dict:
    return {
        "week": settings.premium_price_week,
        "month": settings.premium_price_month,
        "boost": settings.premium_boost_price,
    }


# ─── Premium menyusi ─────────────────────────────────────────────────────────

@router.message(F.text.in_(PREMIUM_TEXTS))
async def open_premium(msg: Message, session: AsyncSession, lang: str) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    cur_lang = (user.lang if user else None) or lang
    text = t("premium_intro", cur_lang)
    if user and is_premium(user):
        text += "\n\n" + t(
            "premium_active",
            cur_lang,
            until=user.premium_until.strftime("%Y-%m-%d %H:%M"),
        )
    await msg.answer(text, reply_markup=kb_premium_inline(cur_lang, _prices()))


@router.message(Command("premium"))
async def cmd_premium(msg: Message, session: AsyncSession, lang: str) -> None:
    await open_premium(msg, session, lang)


# ─── Kim seni like qildi (faqat Premium) ─────────────────────────────────────

@router.message(Command("likers"))
async def cmd_likers(msg: Message, session: AsyncSession, lang: str) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    if not user:
        return
    cur_lang = user.lang or lang
    if not is_premium(user):
        await msg.answer(t("premium_only", cur_lang))
        return
    ids = await repo.likers_of(session, user.tg_id)
    if not ids:
        await msg.answer(t("premium_likers_empty", cur_lang))
        return
    await msg.answer(t("premium_likers_header", cur_lang))
    for liker_id in ids[:10]:
        liker = await repo.get_user(session, liker_id)
        if not liker:
            continue
        photos = await repo.get_photos(session, liker_id)
        caption = profile_caption(liker, viewer=user, lang=cur_lang)
        if not photos:
            await msg.answer(caption)
            continue
        p = photos[0]
        if p.media_type == "video":
            await msg.answer_video(p.file_id, caption=caption)
        else:
            await msg.answer_photo(p.file_id, caption=caption)


# ─── Sotib olish callback ────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("buy:"))
async def buy_pick(call: CallbackQuery, bot: Bot, lang: str) -> None:
    code = call.data.split(":", 1)[1]
    products = get_products()
    p = products.get(code)
    if not p:
        await call.answer()
        return
    try:
        await send_invoice(bot, call.from_user.id, p, lang)
    except Exception as e:
        await call.message.answer(f"⚠️ {e}")
    await call.answer()


# ─── To'lov tasdiqlash ───────────────────────────────────────────────────────

@router.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery) -> None:
    await q.answer(ok=True)


@router.message(F.successful_payment)
async def on_successful_payment(
    msg: Message, session: AsyncSession, lang: str
) -> None:
    sp = msg.successful_payment
    payload = sp.invoice_payload  # "buy:week" / "buy:month" / "buy:boost"
    code = payload.split(":", 1)[1] if ":" in payload else ""
    products = get_products()
    p = products.get(code)
    if not p:
        await msg.answer(t("payment_failed", lang))
        return

    user = await repo.get_user(session, msg.from_user.id)
    if not user:
        return
    cur_lang = user.lang or lang

    if code == "boost":
        new_until = await repo.set_boost(session, user.tg_id, hours=24)
        text = t("boost_done", cur_lang, until=new_until.strftime("%Y-%m-%d %H:%M"))
    else:
        new_until = await repo.extend_premium(session, user.tg_id, days=p.days)
        text = t("payment_success", cur_lang, until=new_until.strftime("%Y-%m-%d %H:%M"))

    await repo.log_payment(
        session,
        user_id=user.tg_id,
        product=code,
        amount=sp.total_amount,
        currency=sp.currency,
        provider="telegram",
        charge_id=sp.telegram_payment_charge_id,
    )
    await msg.answer(text, reply_markup=kb_main(cur_lang))
