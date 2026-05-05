"""Foydalanuvchining tili — DBdan o'qiladi va handlerga uzatiladi."""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import settings
from app.db.models import User


def _resolve_user_id(event: TelegramObject) -> int | None:
    if isinstance(event, (Message, CallbackQuery)):
        return event.from_user.id if event.from_user else None
    return None


class I18nMiddleware(BaseMiddleware):
    """Foydalanuvchi tilini topib `lang` kalitiga qo'yadi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        lang = settings.default_lang
        session = data.get("session")
        user_id = _resolve_user_id(event)

        if session is not None and user_id is not None:
            user = await session.get(User, user_id)
            if user and user.lang:
                lang = user.lang
            data["user"] = user

        # Telegram client tilidan ham fallback olishimiz mumkin
        if user_id is None and isinstance(event, (Message, CallbackQuery)):
            client_lang = (event.from_user.language_code or "").lower() if event.from_user else ""
            if client_lang.startswith(("zh", "cn")):
                lang = "zh"
            elif client_lang.startswith("en"):
                lang = "en"
            elif client_lang.startswith("ru"):
                lang = "ru"

        data["lang"] = lang
        return await handler(event, data)
