"""Konfiguratsiya: barcha sozlamalar .env dan o'qiladi."""
from __future__ import annotations

from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    bot_token: str = Field(..., alias="BOT_TOKEN")
    admin_ids: List[int] = Field(default_factory=list, alias="ADMIN_IDS")

    db_dsn: str = Field(
        "sqlite+aiosqlite:///./dating.db",
        alias="DB_DSN",
        description="SQLAlchemy async DSN",
    )

    payment_provider_token: str = Field("", alias="PAYMENT_PROVIDER_TOKEN")
    payment_currency: str = Field("XTR", alias="PAYMENT_CURRENCY")

    premium_price_week: int = Field(49, alias="PREMIUM_PRICE_WEEK")
    premium_price_month: int = Field(149, alias="PREMIUM_PRICE_MONTH")
    premium_boost_price: int = Field(29, alias="PREMIUM_BOOST_PRICE")

    rate_limit_per_sec: float = Field(0.7, alias="RATE_LIMIT_PER_SEC")
    free_daily_views: int = Field(20, alias="FREE_DAILY_VIEWS")
    default_lang: str = Field("ru", alias="DEFAULT_LANG")
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    @field_validator("admin_ids", mode="before")
    @classmethod
    def _parse_admin_ids(cls, v):
        if v is None or v == "":
            return []
        if isinstance(v, list):
            return [int(x) for x in v if str(x).strip().lstrip("-").isdigit()]
        return [
            int(x.strip())
            for x in str(v).replace(";", ",").split(",")
            if x.strip().lstrip("-").isdigit()
        ]

    @property
    def is_postgres(self) -> bool:
        return self.db_dsn.startswith("postgresql")

    @property
    def is_sqlite(self) -> bool:
        return self.db_dsn.startswith("sqlite")


settings = Settings()  # type: ignore[call-arg]
