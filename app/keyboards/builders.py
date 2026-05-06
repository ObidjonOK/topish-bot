"""Til-aware klaviaturalar."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.locales import t


def kb_main(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("menu_browse", lang))],
            [
                KeyboardButton(text=t("menu_my", lang)),
                KeyboardButton(text=t("menu_edit", lang)),
            ],
            [
                KeyboardButton(text=t("menu_premium", lang)),
                KeyboardButton(text=t("menu_off", lang)),
            ],
        ],
        resize_keyboard=True,
    )


def kb_gender(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t("btn_male", lang)),
                KeyboardButton(text=t("btn_female", lang)),
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_looking_for(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t("btn_look_male", lang)),
                KeyboardButton(text=t("btn_look_female", lang)),
            ],
            [KeyboardButton(text=t("btn_look_any", lang))],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_skip(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("btn_skip", lang))]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_phone_request(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_share_phone", lang), request_contact=True)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_geo_request(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_send_geo", lang), request_location=True)],
            [KeyboardButton(text=t("btn_skip", lang))],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_done(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("btn_done", lang))]],
        resize_keyboard=True,
    )


def kb_browse(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="❤️"),
                KeyboardButton(text="👎"),
                KeyboardButton(text="🚫"),
            ],
            [KeyboardButton(text=t("back_to_menu", lang))],
        ],
        resize_keyboard=True,
    )


def kb_chat(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("btn_chat_stop", lang))]],
        resize_keyboard=True,
    )


def kb_edit_inline(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("edit_name", lang), callback_data="edit:name")],
            [InlineKeyboardButton(text=t("edit_age", lang), callback_data="edit:age")],
            [InlineKeyboardButton(text=t("edit_city", lang), callback_data="edit:city")],
            [InlineKeyboardButton(text=t("edit_bio", lang), callback_data="edit:bio")],
            [InlineKeyboardButton(text=t("edit_photos", lang), callback_data="edit:photos")],
            [InlineKeyboardButton(text=t("edit_looking", lang), callback_data="edit:looking")],
            [InlineKeyboardButton(text=t("edit_geo", lang), callback_data="edit:geo")],
            [InlineKeyboardButton(text=t("edit_radius", lang), callback_data="edit:radius")],
            [InlineKeyboardButton(text=t("edit_age_range", lang), callback_data="edit:age_range")],
            [InlineKeyboardButton(text=t("edit_lang", lang), callback_data="edit:lang")],
            [InlineKeyboardButton(text=t("edit_reset", lang), callback_data="edit:reset")],
        ]
    )


def kb_match_inline(partner_id: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("btn_message", lang),
                    callback_data=f"chat:start:{partner_id}",
                ),
                InlineKeyboardButton(
                    text=t("match_direct", lang),
                    url=f"tg://user?id={partner_id}",
                ),
            ]
        ]
    )


def kb_lang_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


def kb_premium_inline(lang: str, prices: dict) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("premium_week", lang, price=prices["week"]),
                    callback_data="buy:week",
                )
            ],
            [
                InlineKeyboardButton(
                    text=t("premium_month", lang, price=prices["month"]),
                    callback_data="buy:month",
                )
            ],
            [
                InlineKeyboardButton(
                    text=t("premium_boost", lang, price=prices["boost"]),
                    callback_data="buy:boost",
                )
            ],
        ]
    )
