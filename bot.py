"""Dating bot — kirish nuqtasi.

Ishga tushirish:
    python bot.py

Production rejimi uchun:
    1. .env faylini to'ldiring
    2. Alembic migratsiyalarini ishga tushiring:
        alembic upgrade head
    3. python bot.py
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.db.base import init_db
from app.handlers import build_router
from app.middlewares.db import DBSessionMiddleware
from app.middlewares.i18n import I18nMiddleware
from app.middlewares.throttle import ThrottleMiddleware


logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
log = logging.getLogger("dating-bot")


async def main() -> None:
    if not settings.bot_token:
        raise RuntimeError(
            "BOT_TOKEN belgilanmagan. .env yoki muhit o'zgaruvchisini sozlang."
        )

    # SQLite/dev rejimida — tablitsalarni yaratish; PostgreSQLda — Alembic
    if settings.is_sqlite:
        await init_db()
        log.info("SQLite jadvallari tayyor.")

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Middleware tartibi muhim:
    # 1) Throttle — eng tashqarida (db ochilishidan oldin to'xtatish kerak)
    # 2) DB sessiya
    # 3) i18n — DB sessiyaga tayanadi
    dp.update.middleware(ThrottleMiddleware())
    dp.update.middleware(DBSessionMiddleware())
    dp.update.middleware(I18nMiddleware())

    dp.include_router(build_router())

    log.info(
        "Bot ishga tushdi. Adminlar: %s. DB: %s",
        settings.admin_ids or "yo'q",
        "PostgreSQL" if settings.is_postgres else "SQLite",
    )
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Bot to'xtatildi.")
