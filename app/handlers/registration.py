"""Anketani to'ldirish FSM."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.keyboards import (
    kb_done,
    kb_gender,
    kb_geo_request,
    kb_looking_for,
    kb_main,
    kb_phone_request,
    kb_skip,
)
from app.locales import t
from app.states import Reg

router = Router(name="registration")


# ─── Ism ─────────────────────────────────────────────────────────────────────

@router.message(Reg.name, F.text)
async def reg_name(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    name = msg.text.strip()
    if not (1 <= len(name) <= 32):
        await msg.answer(t("name_too_long", lang))
        return
    await state.update_data(name=name)
    await msg.answer(t("ask_phone", lang), reply_markup=kb_phone_request(lang))
    await state.set_state(Reg.phone)


@router.message(Reg.phone, F.contact)
async def reg_phone(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    # Faqat o'z raqamini qabul qilamiz (sharing other people emas)
    if msg.contact.user_id and msg.contact.user_id != msg.from_user.id:
        await msg.answer(t("phone_required", lang), reply_markup=kb_phone_request(lang))
        return
    phone = msg.contact.phone_number
    await state.update_data(phone=phone)
    await msg.answer(t("ask_gender", lang), reply_markup=kb_gender(lang))
    await state.set_state(Reg.gender)


@router.message(Reg.phone)
async def reg_phone_invalid(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await msg.answer(t("phone_required", lang), reply_markup=kb_phone_request(lang))


# ─── Jinsi ───────────────────────────────────────────────────────────────────

def _parse_gender(text: str, lang: str) -> str | None:
    text = text.strip().casefold()
    male_words = {"парень", "guy", "м", "м.", "boy", "male", "y"}
    female_words = {"девушка", "girl", "ж", "ж.", "female", "q"}
    if text in male_words or text.startswith(("парен", "guy")):
        return "male"
    if text in female_words or text.startswith(("девуш", "girl")):
        return "female"
    return None


@router.message(Reg.gender, F.text)
async def reg_gender(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    g = _parse_gender(msg.text or "", lang)
    if g is None:
        await msg.answer(t("ask_gender", lang), reply_markup=kb_gender(lang))
        return
    await state.update_data(gender=g)
    await msg.answer(t("ask_age", lang), reply_markup=ReplyKeyboardRemove())
    await state.set_state(Reg.age)


# ─── Yosh ────────────────────────────────────────────────────────────────────

@router.message(Reg.age, F.text)
async def reg_age(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    txt = (msg.text or "").strip()
    if not txt.isdigit() or not (16 <= int(txt) <= 99):
        await msg.answer(t("age_invalid", lang))
        return
    await state.update_data(age=int(txt))
    await msg.answer(t("ask_looking", lang), reply_markup=kb_looking_for(lang))
    await state.set_state(Reg.looking_for)


# ─── Kim qidiriladi ──────────────────────────────────────────────────────────

def _parse_looking(text: str) -> str | None:
    s = (text or "").casefold()
    if s.startswith(("парн", "guy")):
        return "male"
    if s.startswith(("девуш", "girl")):
        return "female"
    if "равно" in s or "all" in s or "anyone" in s:
        return "any"
    return None


@router.message(Reg.looking_for, F.text)
async def reg_looking(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    v = _parse_looking(msg.text or "")
    if v is None:
        await msg.answer(t("ask_looking", lang), reply_markup=kb_looking_for(lang))
        return
    await state.update_data(looking_for=v)
    await msg.answer(t("ask_city", lang), reply_markup=ReplyKeyboardRemove())
    await state.set_state(Reg.city)


# ─── Shahar ──────────────────────────────────────────────────────────────────

@router.message(Reg.city, F.text)
async def reg_city(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    city = (msg.text or "").strip()
    if not (1 <= len(city) <= 64):
        await msg.answer(t("city_invalid", lang))
        return
    await state.update_data(city=city)
    await msg.answer(t("ask_geo", lang), reply_markup=kb_geo_request(lang))
    await state.set_state(Reg.geo)


# ─── Joylashuv ───────────────────────────────────────────────────────────────

@router.message(Reg.geo, F.location)
async def reg_geo(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await state.update_data(lat=msg.location.latitude, lon=msg.location.longitude)
    await msg.answer(t("ask_bio", lang), reply_markup=kb_skip(lang))
    await state.set_state(Reg.bio)


@router.message(Reg.geo, F.text)
async def reg_geo_skip(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    await state.update_data(lat=None, lon=None)
    await msg.answer(t("ask_bio", lang), reply_markup=kb_skip(lang))
    await state.set_state(Reg.bio)


# ─── O'zi haqida ─────────────────────────────────────────────────────────────

@router.message(Reg.bio, F.text)
async def reg_bio(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    raw = (msg.text or "").strip()
    skip_words = {t("btn_skip", lang).lower(), "пропустить", "skip", "-"}
    bio = "" if raw.lower() in skip_words else raw
    if len(bio) > 500:
        await msg.answer(t("bio_too_long", lang))
        return
    await state.update_data(bio=bio, photos=[])
    await msg.answer(t("ask_photos", lang), reply_markup=kb_done(lang))
    await state.set_state(Reg.photos)


# ─── Foto/video — bir nechta ────────────────────────────────────────────────

MAX_PHOTOS = 5


def _normalize_done(text: str, lang: str) -> bool:
    if not text:
        return False
    target = t("btn_done", lang).strip().lower()
    return text.strip().lower() == target


@router.message(Reg.photos, F.photo)
async def reg_photo(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    photos = list(data.get("photos", []))
    if len(photos) >= MAX_PHOTOS:
        await msg.answer(t("photos_max", lang))
        return
    photos.append((msg.photo[-1].file_id, "photo"))
    await state.update_data(photos=photos)
    await msg.answer(f"📸 {len(photos)}/{MAX_PHOTOS}")


@router.message(Reg.photos, F.video)
async def reg_video(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    photos = list(data.get("photos", []))
    if len(photos) >= MAX_PHOTOS:
        await msg.answer(t("photos_max", lang))
        return
    photos.append((msg.video.file_id, "video"))
    await state.update_data(photos=photos)
    await msg.answer(f"🎬 {len(photos)}/{MAX_PHOTOS}")


@router.message(Reg.photos, F.video_note)
async def reg_video_note(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    photos = list(data.get("photos", []))
    if len(photos) >= MAX_PHOTOS:
        await msg.answer(t("photos_max", lang))
        return
    photos.append((msg.video_note.file_id, "video_note"))
    await state.update_data(photos=photos)
    await msg.answer(f"⚪️ {len(photos)}/{MAX_PHOTOS}")


@router.message(Reg.photos, F.text)
async def reg_photos_done(msg: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    lang = data.get("lang", "ru")
    if not _normalize_done(msg.text, lang):
        await msg.answer(t("media_only", lang))
        return
    photos = list(data.get("photos", []))
    if not photos:
        await msg.answer(t("photo_required", lang))
        return

    user_data = {
        "tg_id": msg.from_user.id,
        "name": data["name"],
        "phone": data.get("phone"),
        "age": data["age"],
        "gender": data["gender"],
        "looking_for": data["looking_for"],
        "city": data["city"],
        "bio": data.get("bio", ""),
        "lat": data.get("lat"),
        "lon": data.get("lon"),
        "lang": lang,
    }
    await repo.upsert_user(session, user_data)
    await repo.replace_photos(session, msg.from_user.id, photos)
    await state.clear()
    await msg.answer(t("registration_done", lang), reply_markup=kb_main(lang))
