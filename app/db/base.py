"""SQLAlchemy 2.0 async engine va sessiya."""
from __future__ import annotations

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


async def init_db() -> None:
    """Migratsiyalarsiz birinchi ishga tushirish uchun (dev rejimi).

    Production uchun har doim Alembic migratsiyalardan foydalaning.
    """
    # Modellarni metadataga ulash uchun import qilamiz.
    from app.db import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
