"""SQLAlchemy 2.0 async engine va sessiya."""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


class Base(DeclarativeBase):
    """Barcha modellar uchun umumiy baza."""


engine = create_async_engine(
    settings.db_dsn,
    echo=False,
    pool_pre_ping=True,
)

async_session: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine, expire_on_commit=False, class_=AsyncSession
)


# SQLite uchun "yumshoq" auto-migratsiyalar — yangi ustunlarni qo'shadi.
# Production PostgreSQL'da Alembic ishlatamiz.
SQLITE_AUTO_COLUMNS = [
    ("users", "phone", "VARCHAR(20)"),
]


async def _sqlite_auto_migrate(conn) -> None:
    for table, column, coltype in SQLITE_AUTO_COLUMNS:
        res = await conn.execute(text(f"PRAGMA table_info({table})"))
        cols = [row[1] for row in res.fetchall()]
        if column not in cols:
            await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}"))


async def init_db() -> None:
    """Migratsiyalarsiz birinchi ishga tushirish uchun (dev rejimi).

    Production uchun har doim Alembic migratsiyalardan foydalaning.
    """
    from app.db import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if settings.is_sqlite:
            await _sqlite_auto_migrate(conn)
