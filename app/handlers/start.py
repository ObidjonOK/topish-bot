"""/start — yangi foydalanuvchi yoki menyuga qaytish."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.keyboards import kb_lang_inline, kb_main
from app.locales import t
from app.states import Lang, Reg

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext, session: AsyncSession, lang: str) -> None:
    await state.clear()
    user = await repo.get_user(session, msg.from_user.id)

    if user and user.is_banned:
        await msg.answer(t("banned", user.lang or lang))
        return

    if user:
        await repo.set_field(session, user.tg_id, is_active=True)
        await msg.answer(t("welcome_back", user.lang or lang), reply_markup=kb_main(user.lang or lang))
        return

    # Yangi foydalanuvchi — avval tilni tanlaymiz
    await msg.answer(t("lang_choose"), reply_markup=ReplyKeyboardRemove())
    await msg.answer("👇", reply_markup=kb_lang_inline())
    await state.set_state(Lang.choose)
