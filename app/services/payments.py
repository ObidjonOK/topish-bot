"""To'lov xizmati — Telegram Stars (XTR) asosiy, kelajakda Click/Payme."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from aiogram import Bot
from aiogram.types import LabeledPrice

from app.config import settings


PRODUCT = Literal["week", "month", "boost"]


@dataclass(frozen=True)
class Product:
    code: PRODUCT
    days: int
    price: int          # XTR (yoki kopeyka — provider tokenli rejimda)
    title_key: str      # ko'rsatish uchun lokalizatsiya kaliti emas, balki to'g'ri matnli sarlavha


def get_products() -> dict[PRODUCT, Product]:
    return {
        "week": Product("week", 7, settings.premium_price_week, "Premium 1 week"),
        "month": Product("month", 30, settings.premium_price_month, "Premium 1 month"),
        "boost": Product("boost", 0, settings.premium_boost_price, "Profile Boost 24h"),
    }


def product_titles(lang: str) -> dict[PRODUCT, str]:
    if lang == "uz":
        return {
            "week": "💎 Premium — 1 hafta",
            "month": "💎 Premium — 1 oy",
            "boost": "🚀 Boost — 24 soat",
        }
    if lang == "ru":
        return {
            "week": "💎 Премиум — 1 неделя",
            "month": "💎 Премиум — 1 месяц",
            "boost": "🚀 Boost — 24 часа",
        }
    return {
        "week": "💎 Premium — 1 week",
        "month": "💎 Premium — 1 month",
        "boost": "🚀 Boost — 24 hours",
    }


async def send_invoice(
    bot: Bot,
    chat_id: int,
    product: Product,
    lang: str,
) -> None:
    """Telegram Stars yoki klassik provider orqali invoys yuborish.

    XTR (Stars) holatida `provider_token` BO'SH bo'lishi shart.
    """
    titles = product_titles(lang)
    title = titles[product.code]
    description = (
        "Premium subscription for the dating bot."
        if lang == "en"
        else "Tanishuv boti uchun Premium obuna." if lang == "uz"
        else "Премиум-подписка для бота знакомств."
    )

    currency = settings.payment_currency or "XTR"
    prices = [LabeledPrice(label=title, amount=product.price)]

    await bot.send_invoice(
        chat_id=chat_id,
        title=title,
        description=description,
        payload=f"buy:{product.code}",
        provider_token=settings.payment_provider_token,  # XTR uchun bo'sh
        currency=currency,
        prices=prices,
        start_parameter="premium",
    )
