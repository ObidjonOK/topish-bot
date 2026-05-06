"""/start — yangi foydalanuvchi yoki menyuga qaytish, /users — jami soni."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.keyboards import kb_lang_inline, kb_main
from app.locales import t
from app.states import Lang

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext, session: AsyncSession, lang: str) -> None:
    await state.clear()
    user = await repo.get_user(session, msg.from_user.id)

    if user and user.is_banned:
        await msg.answer(t("banned", user.lang or lang))
        return

    total = await repo.count_active_users(session)

    if user:
        cur_lang = user.lang or lang
        await repo.set_field(session, user.tg_id, is_active=True)
        text = t("welcome_back", cur_lang) + "\n\n" + t("users_count", cur_lang, count=total)
        await msg.answer(text, reply_markup=kb_main(cur_lang))
        return

    # Yangi foydalanuvchi — avval tilni tanlaymiz
    await msg.answer(t("lang_choose", lang), reply_markup=ReplyKeyboardRemove())
    await msg.answer(t("users_count", lang, count=total), reply_markup=kb_lang_inline())
    await state.set_state(Lang.choose)


@router.message(Command("users"))
async def cmd_users(msg: Message, session: AsyncSession, lang: str) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    cur_lang = (user.lang if user else None) or lang
    total = await repo.count_active_users(session)
    await msg.answer(t("users_count", cur_lang, count=total))
