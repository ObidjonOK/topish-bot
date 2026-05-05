"""Anonim chat — bot orqali xabar uzatish."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.keyboards import kb_chat, kb_main
from app.locales import LANGS, t
from app.states import ChatMode

router = Router(name="chat")

CHAT_STOP_TEXTS = {LANGS[c].get("btn_chat_stop", "") for c in LANGS}


# ─── Chatni boshlash ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("chat:start:"))
async def chat_start(
    call: CallbackQuery, state: FSMContext, bot: Bot, session: AsyncSession, lang: str
) -> None:
    partner_id = int(call.data.split(":")[2])
    me = await repo.get_user(session, call.from_user.id)
    them = await repo.get_user(session, partner_id)
    if not me or not them:
        await call.answer()
        return
    if not await repo.has_mutual_like(session, me.tg_id, partner_id):
        await call.answer(t("chat_only_match", me.lang or lang), show_alert=True)
        return
    if them.in_chat_with and them.in_chat_with != me.tg_id:
        await call.answer(t("chat_busy", me.lang or lang), show_alert=True)
        return

    await repo.set_field(session, me.tg_id, in_chat_with=partner_id)
    await repo.set_field(session, partner_id, in_chat_with=me.tg_id)
    await state.set_state(ChatMode.talking)

    cur_lang = me.lang or lang
    them_lang = them.lang or lang
    try:
        await bot.send_message(
            partner_id,
            f"💬 <b>{me.name}</b>",
            reply_markup=kb_chat(them_lang),
        )
    except Exception:
        pass
    await call.message.answer(t("chat_started", cur_lang), reply_markup=kb_chat(cur_lang))
    await call.answer()


# ─── Chatni tugatish ─────────────────────────────────────────────────────────

@router.message(F.text.in_(CHAT_STOP_TEXTS))
async def chat_stop(
    msg: Message, state: FSMContext, bot: Bot, session: AsyncSession, lang: str
) -> None:
    me = await repo.get_user(session, msg.from_user.id)
    if not me or not me.in_chat_with:
        await msg.answer(t("welcome_back", lang), reply_markup=kb_main(lang))
        await state.clear()
        return
    partner_id = me.in_chat_with
    await repo.set_field(session, me.tg_id, in_chat_with=None)
    await repo.set_field(session, partner_id, in_chat_with=None)
    await state.clear()
    await msg.answer(t("chat_ended", lang), reply_markup=kb_main(lang))
    them = await repo.get_user(session, partner_id)
    them_lang = (them.lang if them else None) or lang
    try:
        await bot.send_message(
            partner_id, t("chat_partner_left", them_lang), reply_markup=kb_main(them_lang)
        )
    except Exception:
        pass


# ─── Xabarlarni uzatish ──────────────────────────────────────────────────────

@router.message(F.chat.type == "private")
async def chat_relay(msg: Message, bot: Bot, session: AsyncSession, lang: str) -> None:
    me = await repo.get_user(session, msg.from_user.id)
    if not me or not me.in_chat_with:
        if me:
            cur_lang = me.lang or lang
            await msg.answer(t("welcome_back", cur_lang), reply_markup=kb_main(cur_lang))
        else:
            await msg.answer(t("welcome_new", lang))
        return
    partner_id = me.in_chat_with
    cur_lang = me.lang or lang
    prefix = f"<b>{me.name}</b>:\n"
    try:
        if msg.text:
            await bot.send_message(partner_id, prefix + msg.text)
        elif msg.photo:
            await bot.send_photo(
                partner_id, msg.photo[-1].file_id, caption=prefix + (msg.caption or "")
            )
        elif msg.voice:
            await bot.send_voice(partner_id, msg.voice.file_id, caption=prefix.strip())
        elif msg.video:
            await bot.send_video(
                partner_id, msg.video.file_id, caption=prefix + (msg.caption or "")
            )
        elif msg.video_note:
            await bot.send_video_note(partner_id, msg.video_note.file_id)
        elif msg.sticker:
            await bot.send_sticker(partner_id, msg.sticker.file_id)
        elif msg.document:
            await bot.send_document(
                partner_id, msg.document.file_id, caption=prefix + (msg.caption or "")
            )
        else:
            await msg.answer(t("relay_unsupported", cur_lang))
    except Exception:
        await msg.answer(t("delivery_failed", cur_lang))
