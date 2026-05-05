"""Til tanlash."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.keyboards import kb_lang_inline, kb_main
from app.locales import t
from app.states import Reg

router = Router(name="language")


@router.message(Command("lang"))
async def cmd_lang(msg: Message) -> None:
    await msg.answer(t("lang_choose"), reply_markup=kb_lang_inline())


@router.callback_query(F.data.startswith("lang:"))
async def pick_lang(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    new_lang = call.data.split(":", 1)[1]
    if new_lang not in ("ru", "en", "zh"):
        await call.answer()
        return

    user = await repo.get_user(session, call.from_user.id)
    if user:
        user.lang = new_lang
        await call.message.answer(t("lang_set", new_lang), reply_markup=kb_main(new_lang))
    else:
        # Yangi foydalanuvchi: tilni FSM datasiga saqlab, ro'yxatdan o'tishga o'tamiz
        await state.update_data(lang=new_lang)
        await call.message.answer(t("welcome_new", new_lang), reply_markup=ReplyKeyboardRemove())
        await state.set_state(Reg.name)
    await call.answer()
