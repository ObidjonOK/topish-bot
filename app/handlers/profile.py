"""Anketani ko'rish va tahrirlash."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InputMediaPhoto,
    InputMediaVideo,
    Message,
    ReplyKeyboardRemove,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.keyboards import (
    kb_done,
    kb_edit_inline,
    kb_geo_request,
    kb_lang_inline,
    kb_looking_for,
    kb_main,
    kb_skip,
)
from app.locales import LANGS, t
from app.states import EditField, Reg
from app.utils.format import profile_caption


router = Router(name="profile")


def _texts_for(key: str) -> set[str]:
    """Bir matn kalitining hamma tildagi qiymatlari (filterlar uchun)."""
    return {LANGS[code].get(key, "") for code in LANGS}


MY_TEXTS = _texts_for("menu_my")
EDIT_TEXTS = _texts_for("menu_edit")
OFF_TEXTS = _texts_for("menu_off")


# ─── Mening anketam ──────────────────────────────────────────────────────────

@router.message(F.text.in_(MY_TEXTS))
async def show_my_profile(msg: Message, session: AsyncSession, lang: str) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    if not user:
        return
    cur_lang = user.lang or lang
    photos = await repo.get_photos(session, user.tg_id)
    caption = profile_caption(user, viewer=user, lang=cur_lang)
    if not photos:
        await msg.answer(caption, reply_markup=kb_main(cur_lang))
        return
    if len(photos) == 1:
        p = photos[0]
        if p.media_type == "video":
            await msg.answer_video(p.file_id, caption=caption, reply_markup=kb_main(cur_lang))
        elif p.media_type == "video_note":
            await msg.answer_video_note(p.file_id)
            await msg.answer(caption, reply_markup=kb_main(cur_lang))
        else:
            await msg.answer_photo(p.file_id, caption=caption, reply_markup=kb_main(cur_lang))
        return
    media = []
    for i, p in enumerate(photos):
        cap = caption if i == 0 else None
        if p.media_type == "video":
            media.append(InputMediaVideo(media=p.file_id, caption=cap))
        else:
            media.append(InputMediaPhoto(media=p.file_id, caption=cap))
    await msg.answer_media_group(media)


# ─── Tahrirlash menyusi ──────────────────────────────────────────────────────

@router.message(F.text.in_(EDIT_TEXTS))
async def edit_menu(msg: Message, session: AsyncSession, lang: str) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    cur_lang = (user.lang if user else None) or lang
    await msg.answer(t("edit_what", cur_lang), reply_markup=kb_edit_inline(cur_lang))


# ─── Anketani o'chirish ──────────────────────────────────────────────────────

@router.message(F.text.in_(OFF_TEXTS))
async def turn_off(msg: Message, session: AsyncSession, lang: str) -> None:
    user = await repo.get_user(session, msg.from_user.id)
    if not user:
        return
    cur_lang = user.lang or lang
    await repo.set_field(session, user.tg_id, is_active=False)
    await msg.answer(t("profile_off", cur_lang), reply_markup=ReplyKeyboardRemove())


# ─── Tahrirlash inline ───────────────────────────────────────────────────────

EDIT_PROMPTS = {
    "name": "ask_name",
    "age": "ask_age",
    "city": "ask_city",
    "bio": "ask_bio",
    "looking": "ask_looking",
    "geo": "ask_geo",
    "radius": "ask_radius",
    "age_range": "ask_age_range",
}


@router.callback_query(F.data.startswith("edit:"))
async def edit_pick(call: CallbackQuery, state: FSMContext, lang: str) -> None:
    field = call.data.split(":", 1)[1]
    if field == "reset":
        await state.update_data(lang=lang)
        await call.message.answer(t("ask_name", lang), reply_markup=ReplyKeyboardRemove())
        await state.set_state(Reg.name)
        await call.answer()
        return
    if field == "lang":
        await call.message.answer(t("lang_choose"), reply_markup=kb_lang_inline())
        await call.answer()
        return
    if field == "photos":
        await state.set_state(EditField.photos)
        await state.update_data(edit_photos=[])
        await call.message.answer(t("ask_photos", lang), reply_markup=kb_done(lang))
        await call.answer()
        return

    key = EDIT_PROMPTS.get(field)
    if not key:
        await call.answer()
        return

    await state.set_state(EditField.waiting)
    await state.update_data(edit_field=field)

    if field == "looking":
        await call.message.answer(t(key, lang), reply_markup=kb_looking_for(lang))
    elif field == "geo":
        await call.message.answer(t(key, lang), reply_markup=kb_geo_request(lang))
    elif field == "bio":
        await call.message.answer(t(key, lang), reply_markup=kb_skip(lang))
    else:
        await call.message.answer(t(key, lang), reply_markup=ReplyKeyboardRemove())
    await call.answer()


# ─── Tahrirlash — qiymatni qabul qilish ─────────────────────────────────────

@router.message(EditField.waiting, F.location)
async def edit_apply_geo(
    msg: Message, state: FSMContext, session: AsyncSession, lang: str
) -> None:
    data = await state.get_data()
    if data.get("edit_field") != "geo":
        return
    await repo.set_field(
        session,
        msg.from_user.id,
        lat=msg.location.latitude,
        lon=msg.location.longitude,
    )
    await state.clear()
    await msg.answer(t("saved", lang), reply_markup=kb_main(lang))


@router.message(EditField.waiting)
async def edit_apply(
    msg: Message, state: FSMContext, session: AsyncSession, lang: str
) -> None:
    data = await state.get_data()
    field = data.get("edit_field")
    if not field:
        await state.clear()
        return
    tg_id = msg.from_user.id

    try:
        if field == "name":
            v = (msg.text or "").strip()
            if not (1 <= len(v) <= 32):
                await msg.answer(t("name_too_long", lang))
                return
            await repo.set_field(session, tg_id, name=v)
        elif field == "age":
            txt = (msg.text or "").strip()
            if not txt.isdigit() or not (16 <= int(txt) <= 99):
                await msg.answer(t("age_invalid", lang))
                return
            await repo.set_field(session, tg_id, age=int(txt))
        elif field == "city":
            v = (msg.text or "").strip()
            if not (1 <= len(v) <= 64):
                await msg.answer(t("city_invalid", lang))
                return
            await repo.set_field(session, tg_id, city=v)
        elif field == "bio":
            raw = (msg.text or "").strip()
            skip_words = {t("btn_skip", lang).lower(), "skip", "пропустить", "-"}
            v = "" if raw.lower() in skip_words else raw
            if len(v) > 500:
                await msg.answer(t("bio_too_long", lang))
                return
            await repo.set_field(session, tg_id, bio=v)
        elif field == "looking":
            from app.handlers.registration import _parse_looking

            v = _parse_looking(msg.text or "")
            if v is None:
                await msg.answer(t("ask_looking", lang), reply_markup=kb_looking_for(lang))
                return
            await repo.set_field(session, tg_id, looking_for=v)
        elif field == "radius":
            txt = (msg.text or "").strip()
            if not txt.isdigit() or not (0 <= int(txt) <= 10000):
                await msg.answer(t("radius_invalid", lang))
                return
            await repo.set_field(session, tg_id, search_radius_km=int(txt))
        elif field == "age_range":
            txt = (msg.text or "").strip().replace(" ", "")
            if "-" not in txt:
                await msg.answer(t("age_range_invalid", lang))
                return
            try:
                lo_s, hi_s = txt.split("-", 1)
                lo, hi = int(lo_s), int(hi_s)
                if not (16 <= lo <= hi <= 99):
                    raise ValueError
            except Exception:
                await msg.answer(t("age_range_invalid", lang))
                return
            await repo.set_field(session, tg_id, age_min=lo, age_max=hi)
        elif field == "geo":
            return  # textual input — kutamiz qaytadan
        else:
            return
    finally:
        await state.clear()
    await msg.answer(t("saved", lang), reply_markup=kb_main(lang))


# ─── Foto tahrirlash — qayta yuklash ─────────────────────────────────────────

@router.message(EditField.photos, F.photo)
async def edit_photo_add(msg: Message, state: FSMContext, lang: str) -> None:
    data = await state.get_data()
    items = list(data.get("edit_photos", []))
    if len(items) >= 5:
        await msg.answer(t("photos_max", lang))
        return
    items.append((msg.photo[-1].file_id, "photo"))
    await state.update_data(edit_photos=items)
    await msg.answer(f"📸 {len(items)}/5")


@router.message(EditField.photos, F.video)
async def edit_video_add(msg: Message, state: FSMContext, lang: str) -> None:
    data = await state.get_data()
    items = list(data.get("edit_photos", []))
    if len(items) >= 5:
        await msg.answer(t("photos_max", lang))
        return
    items.append((msg.video.file_id, "video"))
    await state.update_data(edit_photos=items)
    await msg.answer(f"🎬 {len(items)}/5")


@router.message(EditField.photos, F.text)
async def edit_photos_done(
    msg: Message, state: FSMContext, session: AsyncSession, lang: str
) -> None:
    data = await state.get_data()
    target = t("btn_done", lang).strip().lower()
    if (msg.text or "").strip().lower() != target:
        await msg.answer(t("media_only", lang))
        return
    items = list(data.get("edit_photos", []))
    if not items:
        await msg.answer(t("photo_required", lang))
        return
    await repo.replace_photos(session, msg.from_user.id, items)
    await state.clear()
    await msg.answer(t("saved", lang), reply_markup=kb_main(lang))
