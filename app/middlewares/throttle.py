"""Anti-spam: TTL-cache asosida flud himoyasi."""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from cachetools import TTLCache

from app.config import settings
from app.locales import t


class ThrottleMiddleware(BaseMiddleware):
    """Bir foydalanuvchidan ketma-ket kelgan xabarlarni cheklab turadi."""

    def __init__(self, rate_per_sec: float | None = None) -> None:
        self.rate = rate_per_sec or settings.rate_limit_per_sec
        # TTLCache: keyni `rate` soniya ushlab turadi
        self.cache: TTLCache = TTLCache(maxsize=10_000, ttl=max(self.rate, 0.1))

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        uid = None
        if isinstance(event, (Message, CallbackQuery)) and event.from_user:
            uid = event.from_user.id

        if uid is not None:
            if uid in self.cache:
                lang = data.get("lang", settings.default_lang)
                # Faqat Message uchun ogohlantiramiz; callbackga tinch javob beramiz
                if isinstance(event, Message):
                    try:
                        await event.answer(t("too_fast", lang))
                    except Exception:
                        pass
                if isinstance(event, CallbackQuery):
                    try:
                        await event.answer(t("too_fast", lang), show_alert=False)
                    except Exception:
                        pass
                return  # handlerni ishga tushirmaymiz
            self.cache[uid] = True
        return await handler(event, data)
