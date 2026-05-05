"""
Telegram bot — аналог @leomatchbot / Дайвинчик.
MVP в одном файле: анкета, поиск, свайпы, мэтчи, анонимный чат через бота, жалобы и модерация.

Запуск:
    1. pip install -r requirements.txt
    2. Получить токен у @BotFather и положить его в переменную окружения BOT_TOKEN
       (или прописать в .env). При желании — ADMIN_IDS="111,222" для админов.
    3. python bot.py
"""
from __future__ import annotations

import asyncio
import logging
import os
import sqlite3
from contextlib import contextmanager
from typing import Iterable, Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

# ──────────────────────────────────────────────────────────────────────────────
# Конфигурация
# ──────────────────────────────────────────────────────────────────────────────

# Подгружаем .env, если он есть (не обязательная зависимость)
try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS: set[int] = {
    int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.isdigit()
}
DB_PATH = os.getenv("DB_PATH", "dating.db")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
log = logging.getLogger("dating-bot")


# ──────────────────────────────────────────────────────────────────────────────
# База данных (SQLite)
# ──────────────────────────────────────────────────────────────────────────────

def db_init() -> None:
    with db() as cur:
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                tg_id        INTEGER PRIMARY KEY,
                name         TEXT    NOT NULL,
                age          INTEGER NOT NULL,
                gender       TEXT    NOT NULL,        -- 'male' | 'female'
                looking_for  TEXT    NOT NULL,        -- 'male' | 'female' | 'any'
                city         TEXT    NOT NULL,
                bio          TEXT,
                photo_id     TEXT    NOT NULL,
                is_active    INTEGER NOT NULL DEFAULT 1,
                is_banned    INTEGER NOT NULL DEFAULT 0,
                in_chat_with INTEGER,                  -- tg_id собеседника, если идёт чат
                created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reactions (
                from_id    INTEGER NOT NULL,
                to_id      INTEGER NOT NULL,
                type       TEXT    NOT NULL,          -- 'like' | 'dislike'
                created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (from_id, to_id)
            );

            CREATE TABLE IF NOT EXISTS matches (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user1_id   INTEGER NOT NULL,
                user2_id   INTEGER NOT NULL,
                created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (user1_id, user2_id)
            );

            CREATE TABLE IF NOT EXISTS complaints (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                from_id    INTEGER NOT NULL,
                to_id      INTEGER NOT NULL,
                reason     TEXT,
                created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
                handled    INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_reactions_from ON reactions(from_id);
            CREATE INDEX IF NOT EXISTS idx_reactions_to   ON reactions(to_id);
            CREATE INDEX IF NOT EXISTS idx_complaints_to  ON complaints(to_id);
            """
        )


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    finally:
        conn.close()


# ── Вспомогательные функции для работы с БД ──────────────────────────────────

def get_user(tg_id: int) -> Optional[sqlite3.Row]:
    with db() as cur:
        cur.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
        return cur.fetchone()


def upsert_user(data: dict) -> None:
    fields = ["tg_id", "name", "age", "gender", "looking_for", "city", "bio", "photo_id"]
    values = [data[f] for f in fields]
    with db() as cur:
        cur.execute(
            f"""
            INSERT INTO users ({", ".join(fields)})
            VALUES ({", ".join("?" * len(fields))})
            ON CONFLICT(tg_id) DO UPDATE SET
                name        = excluded.name,
                age         = excluded.age,
                gender      = excluded.gender,
                looking_for = excluded.looking_for,
                city        = excluded.city,
                bio         = excluded.bio,
                photo_id    = excluded.photo_id,
                is_active   = 1
            """,
            values,
        )


def set_user_field(tg_id: int, field: str, value) -> None:
    allowed = {"name", "age", "gender", "looking_for", "city", "bio", "photo_id",
               "is_active", "is_banned", "in_chat_with"}
    if field not in allowed:
        raise ValueError(f"Запрещённое поле: {field}")
    with db() as cur:
        cur.execute(f"UPDATE users SET {field} = ? WHERE tg_id = ?", (value, tg_id))


def find_candidate(viewer: sqlite3.Row) -> Optional[sqlite3.Row]:
    """Подбираем следующую анкету для просмотра."""
    gender_filter = ""
    params: list = [viewer["tg_id"], viewer["tg_id"]]
    if viewer["looking_for"] in ("male", "female"):
        gender_filter = "AND u.gender = ?"
        params.append(viewer["looking_for"])
    # Тоже учитываем, что мы попадаем под предпочтения кандидата
    params.append(viewer["gender"])

    with db() as cur:
        cur.execute(
            f"""
            SELECT u.*
            FROM users u
            WHERE u.tg_id != ?
              AND u.is_active = 1
              AND u.is_banned = 0
              AND u.tg_id NOT IN (SELECT to_id FROM reactions WHERE from_id = ?)
              {gender_filter}
              AND (u.looking_for = 'any' OR u.looking_for = ?)
            ORDER BY
                -- сначала те, кто уже лайкнул нас (потенциальный мэтч)
                (SELECT 1 FROM reactions r
                  WHERE r.from_id = u.tg_id AND r.to_id = u.tg_id) DESC,
                RANDOM()
            LIMIT 1
            """,
            params,
        )
        return cur.fetchone()


def add_reaction(from_id: int, to_id: int, kind: str) -> None:
    with db() as cur:
        cur.execute(
            """
            INSERT INTO reactions (from_id, to_id, type) VALUES (?, ?, ?)
            ON CONFLICT(from_id, to_id) DO UPDATE SET type = excluded.type
            """,
            (from_id, to_id, kind),
        )


def has_mutual_like(a: int, b: int) -> bool:
    with db() as cur:
        cur.execute(
            """
            SELECT 1 FROM reactions
             WHERE from_id = ? AND to_id = ? AND type = 'like'
            """,
            (a, b),
        )
        ab = cur.fetchone()
        cur.execute(
            """
            SELECT 1 FROM reactions
             WHERE from_id = ? AND to_id = ? AND type = 'like'
            """,
            (b, a),
        )
        ba = cur.fetchone()
        return bool(ab and ba)


def create_match(a: int, b: int) -> None:
    u1, u2 = sorted((a, b))
    with db() as cur:
        cur.execute(
            "INSERT OR IGNORE INTO matches (user1_id, user2_id) VALUES (?, ?)",
            (u1, u2),
        )


def add_complaint(from_id: int, to_id: int, reason: str) -> int:
    with db() as cur:
        cur.execute(
            "INSERT INTO complaints (from_id, to_id, reason) VALUES (?, ?, ?)",
            (from_id, to_id, reason),
        )
        return cur.lastrowid or 0


def count_open_complaints(tg_id: int) -> int:
    with db() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM complaints WHERE to_id = ? AND handled = 0",
            (tg_id,),
        )
        return cur.fetchone()["c"]


# ──────────────────────────────────────────────────────────────────────────────
# FSM состояния
# ──────────────────────────────────────────────────────────────────────────────

class Reg(StatesGroup):
    name = State()
    gender = State()
    age = State()
    looking_for = State()
    city = State()
    bio = State()
    photo = State()


class Browse(StatesGroup):
    viewing = State()


class ChatMode(StatesGroup):
    talking = State()


class Complain(StatesGroup):
    reason = State()


class EditField(StatesGroup):
    waiting = State()


# ──────────────────────────────────────────────────────────────────────────────
# Клавиатуры
# ──────────────────────────────────────────────────────────────────────────────

def kb_main() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👀 Смотреть анкеты")],
            [KeyboardButton(text="👤 Моя анкета"), KeyboardButton(text="✏️ Изменить")],
            [KeyboardButton(text="⏸ Выключить анкету")],
        ],
        resize_keyboard=True,
    )


def kb_gender() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Парень"), KeyboardButton(text="Девушка")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_looking_for() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Парня"), KeyboardButton(text="Девушку")],
            [KeyboardButton(text="Всё равно")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_skip_bio() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Пропустить")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def kb_browse() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❤️"), KeyboardButton(text="👎"), KeyboardButton(text="🚫")],
            [KeyboardButton(text="⏹ В меню")],
        ],
        resize_keyboard=True,
    )


def kb_chat() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⏹ Закончить чат")]],
        resize_keyboard=True,
    )


def kb_edit_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Имя",     callback_data="edit:name")],
            [InlineKeyboardButton(text="Возраст", callback_data="edit:age")],
            [InlineKeyboardButton(text="Город",   callback_data="edit:city")],
            [InlineKeyboardButton(text="О себе",  callback_data="edit:bio")],
            [InlineKeyboardButton(text="Фото",    callback_data="edit:photo")],
            [InlineKeyboardButton(text="Кого ищу", callback_data="edit:looking_for")],
            [InlineKeyboardButton(text="Заполнить заново", callback_data="edit:reset")],
        ]
    )


def kb_match_inline(partner_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Написать", callback_data=f"chat:start:{partner_id}")],
        ]
    )


# ──────────────────────────────────────────────────────────────────────────────
# Тексты
# ──────────────────────────────────────────────────────────────────────────────

GENDER_RU = {"male": "парень", "female": "девушка"}
LOOKING_RU = {"male": "ищу парня", "female": "ищу девушку", "any": "ищу всех"}


def profile_caption(u: sqlite3.Row) -> str:
    bio = (u["bio"] or "").strip()
    head = f"<b>{u['name']}</b>, {u['age']} — {u['city']}"
    if bio:
        return f"{head}\n\n{bio}"
    return head


# ──────────────────────────────────────────────────────────────────────────────
# Роутер и хэндлеры
# ──────────────────────────────────────────────────────────────────────────────

router = Router()


# ── /start и регистрация ─────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext) -> None:
    await state.clear()
    user = get_user(msg.from_user.id)
    if user and user["is_banned"]:
        await msg.answer("⛔️ Доступ к боту закрыт.")
        return
    if user:
        set_user_field(user["tg_id"], "is_active", 1)
        await msg.answer("С возвращением! Чем займёмся?", reply_markup=kb_main())
        return
    await msg.answer(
        "Привет! 👋 Это бот знакомств.\n\n"
        "Сейчас заполним короткую анкету. Как тебя зовут?",
        reply_markup=ReplyKeyboardRemove(),
    )
    await state.set_state(Reg.name)


@router.message(Reg.name, F.text)
async def reg_name(msg: Message, state: FSMContext) -> None:
    name = msg.text.strip()
    if not (1 <= len(name) <= 32):
        await msg.answer("Имя должно быть от 1 до 32 символов. Попробуй ещё раз.")
        return
    await state.update_data(name=name)
    await msg.answer("Кто ты?", reply_markup=kb_gender())
    await state.set_state(Reg.gender)


@router.message(Reg.gender, F.text)
async def reg_gender(msg: Message, state: FSMContext) -> None:
    txt = msg.text.lower().strip()
    if txt.startswith("парень") or txt == "м":
        gender = "male"
    elif txt.startswith("девушка") or txt == "ж":
        gender = "female"
    else:
        await msg.answer("Выбери одну из кнопок: Парень или Девушка.", reply_markup=kb_gender())
        return
    await state.update_data(gender=gender)
    await msg.answer("Сколько тебе лет? (число от 16 до 99)", reply_markup=ReplyKeyboardRemove())
    await state.set_state(Reg.age)


@router.message(Reg.age, F.text)
async def reg_age(msg: Message, state: FSMContext) -> None:
    txt = msg.text.strip()
    if not txt.isdigit() or not (16 <= int(txt) <= 99):
        await msg.answer("Введи число от 16 до 99.")
        return
    await state.update_data(age=int(txt))
    await msg.answer("Кого ищешь?", reply_markup=kb_looking_for())
    await state.set_state(Reg.looking_for)


@router.message(Reg.looking_for, F.text)
async def reg_looking_for(msg: Message, state: FSMContext) -> None:
    t = msg.text.lower().strip()
    if t.startswith("парня"):
        v = "male"
    elif t.startswith("девушк"):
        v = "female"
    elif "равно" in t or "всё" in t or "все" in t:
        v = "any"
    else:
        await msg.answer("Выбери из кнопок.", reply_markup=kb_looking_for())
        return
    await state.update_data(looking_for=v)
    await msg.answer("В каком городе ты живёшь?", reply_markup=ReplyKeyboardRemove())
    await state.set_state(Reg.city)


@router.message(Reg.city, F.text)
async def reg_city(msg: Message, state: FSMContext) -> None:
    city = msg.text.strip()
    if not (1 <= len(city) <= 64):
        await msg.answer("Город — от 1 до 64 символов.")
        return
    await state.update_data(city=city)
    await msg.answer(
        "Расскажи пару слов о себе (или нажми «Пропустить»).",
        reply_markup=kb_skip_bio(),
    )
    await state.set_state(Reg.bio)


@router.message(Reg.bio, F.text)
async def reg_bio(msg: Message, state: FSMContext) -> None:
    bio = "" if msg.text.strip().lower() == "пропустить" else msg.text.strip()
    if len(bio) > 500:
        await msg.answer("Слишком длинно — максимум 500 символов.")
        return
    await state.update_data(bio=bio)
    await msg.answer(
        "И последнее — пришли своё фото 📸",
        reply_markup=ReplyKeyboardRemove(),
    )
    await state.set_state(Reg.photo)


@router.message(Reg.photo, F.photo)
async def reg_photo(msg: Message, state: FSMContext) -> None:
    photo_id = msg.photo[-1].file_id
    data = await state.get_data()
    upsert_user(
        {
            "tg_id": msg.from_user.id,
            "name": data["name"],
            "age": data["age"],
            "gender": data["gender"],
            "looking_for": data["looking_for"],
            "city": data["city"],
            "bio": data.get("bio", ""),
            "photo_id": photo_id,
        }
    )
    await state.clear()
    await msg.answer("✅ Анкета готова! Можешь смотреть других.", reply_markup=kb_main())


@router.message(Reg.photo)
async def reg_photo_invalid(msg: Message) -> None:
    await msg.answer("Жду именно фото — пришли картинку.")


# ── Главное меню ─────────────────────────────────────────────────────────────

@router.message(F.text == "👤 Моя анкета")
async def show_my_profile(msg: Message) -> None:
    u = get_user(msg.from_user.id)
    if not u:
        await msg.answer("Сначала /start — заполним анкету.")
        return
    look = LOOKING_RU.get(u["looking_for"], u["looking_for"])
    caption = (
        f"{profile_caption(u)}\n\n"
        f"Я: {GENDER_RU[u['gender']]} • {look}\n"
        f"Статус: {'активна' if u['is_active'] else 'выключена'}"
    )
    await msg.answer_photo(u["photo_id"], caption=caption, reply_markup=kb_main())


@router.message(F.text == "✏️ Изменить")
async def edit_menu(msg: Message) -> None:
    if not get_user(msg.from_user.id):
        await msg.answer("Сначала /start.")
        return
    await msg.answer("Что меняем?", reply_markup=kb_edit_inline())


@router.message(F.text == "⏸ Выключить анкету")
async def turn_off(msg: Message) -> None:
    if get_user(msg.from_user.id):
        set_user_field(msg.from_user.id, "is_active", 0)
        await msg.answer(
            "Анкета выключена — тебя не показывают другим. "
            "Чтобы включить обратно, нажми /start.",
            reply_markup=ReplyKeyboardRemove(),
        )


# ── Редактирование полей ─────────────────────────────────────────────────────

EDIT_PROMPTS = {
    "name": "Введи новое имя:",
    "age": "Введи новый возраст (16–99):",
    "city": "Введи новый город:",
    "bio": "Напиши новое «о себе» (или «-» чтобы очистить):",
    "photo": "Пришли новое фото:",
    "looking_for": "Кого ищешь?",
}


@router.callback_query(F.data.startswith("edit:"))
async def edit_pick(call: CallbackQuery, state: FSMContext) -> None:
    field = call.data.split(":", 1)[1]
    if field == "reset":
        await call.message.answer("Перезаполняем с нуля. Как тебя зовут?",
                                  reply_markup=ReplyKeyboardRemove())
        await state.set_state(Reg.name)
        await call.answer()
        return
    if field not in EDIT_PROMPTS:
        await call.answer()
        return
    await state.set_state(EditField.waiting)
    await state.update_data(edit_field=field)
    if field == "looking_for":
        await call.message.answer(EDIT_PROMPTS[field], reply_markup=kb_looking_for())
    else:
        await call.message.answer(EDIT_PROMPTS[field], reply_markup=ReplyKeyboardRemove())
    await call.answer()


@router.message(EditField.waiting)
async def edit_apply(msg: Message, state: FSMContext) -> None:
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
                await msg.answer("От 1 до 32 символов.")
                return
            set_user_field(tg_id, "name", v)
        elif field == "age":
            t = (msg.text or "").strip()
            if not t.isdigit() or not (16 <= int(t) <= 99):
                await msg.answer("Число от 16 до 99.")
                return
            set_user_field(tg_id, "age", int(t))
        elif field == "city":
            v = (msg.text or "").strip()
            if not (1 <= len(v) <= 64):
                await msg.answer("От 1 до 64 символов.")
                return
            set_user_field(tg_id, "city", v)
        elif field == "bio":
            v = (msg.text or "").strip()
            if v == "-":
                v = ""
            if len(v) > 500:
                await msg.answer("Максимум 500 символов.")
                return
            set_user_field(tg_id, "bio", v)
        elif field == "photo":
            if not msg.photo:
                await msg.answer("Пришли именно фото.")
                return
            set_user_field(tg_id, "photo_id", msg.photo[-1].file_id)
        elif field == "looking_for":
            t = (msg.text or "").lower().strip()
            if t.startswith("парня"):
                v = "male"
            elif t.startswith("девушк"):
                v = "female"
            elif "равно" in t or "всё" in t or "все" in t:
                v = "any"
            else:
                await msg.answer("Выбери из кнопок.", reply_markup=kb_looking_for())
                return
            set_user_field(tg_id, "looking_for", v)
        else:
            await msg.answer("Неизвестное поле.")
            return
    finally:
        await state.clear()
    await msg.answer("✅ Сохранено.", reply_markup=kb_main())


# ── Просмотр анкет (свайпы) ──────────────────────────────────────────────────

async def send_next_candidate(bot: Bot, viewer_id: int, state: FSMContext) -> None:
    viewer = get_user(viewer_id)
    if not viewer:
        await bot.send_message(viewer_id, "Сначала /start.")
        return
    cand = find_candidate(viewer)
    if not cand:
        await state.clear()
        await bot.send_message(
            viewer_id,
            "Анкеты закончились 🙃 Загляни позже.",
            reply_markup=kb_main(),
        )
        return
    await state.set_state(Browse.viewing)
    await state.update_data(current=cand["tg_id"])
    await bot.send_photo(
        viewer_id,
        cand["photo_id"],
        caption=profile_caption(cand),
        reply_markup=kb_browse(),
    )


@router.message(F.text == "👀 Смотреть анкеты")
async def start_browsing(msg: Message, state: FSMContext, bot: Bot) -> None:
    u = get_user(msg.from_user.id)
    if not u:
        await msg.answer("Сначала /start.")
        return
    if not u["is_active"]:
        set_user_field(u["tg_id"], "is_active", 1)
    await send_next_candidate(bot, msg.from_user.id, state)


@router.message(Browse.viewing, F.text == "⏹ В меню")
async def stop_browsing(msg: Message, state: FSMContext) -> None:
    await state.clear()
    await msg.answer("Окей, вернулись в меню.", reply_markup=kb_main())


@router.message(Browse.viewing, F.text.in_({"❤️", "👎"}))
async def react(msg: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    target = data.get("current")
    if not target:
        await send_next_candidate(bot, msg.from_user.id, state)
        return
    kind = "like" if msg.text == "❤️" else "dislike"
    add_reaction(msg.from_user.id, target, kind)

    if kind == "like" and has_mutual_like(msg.from_user.id, target):
        create_match(msg.from_user.id, target)
        me = get_user(msg.from_user.id)
        them = get_user(target)
        # Уведомляем обоих
        try:
            await bot.send_photo(
                msg.from_user.id,
                them["photo_id"],
                caption=f"💞 Это мэтч с <b>{them['name']}</b>!",
                reply_markup=kb_match_inline(target),
            )
        except Exception as e:
            log.warning("match notify (me) failed: %s", e)
        try:
            await bot.send_photo(
                target,
                me["photo_id"],
                caption=f"💞 Это мэтч с <b>{me['name']}</b>!",
                reply_markup=kb_match_inline(msg.from_user.id),
            )
        except Exception as e:
            log.warning("match notify (them) failed: %s", e)

    await send_next_candidate(bot, msg.from_user.id, state)


# ── Жалобы ───────────────────────────────────────────────────────────────────

@router.message(Browse.viewing, F.text == "🚫")
async def complain_start(msg: Message, state: FSMContext) -> None:
    data = await state.get_data()
    target = data.get("current")
    if not target:
        return
    await state.set_state(Complain.reason)
    await state.update_data(complain_target=target)
    await msg.answer(
        "Опиши кратко причину жалобы (или отправь «-», чтобы пропустить):",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(Complain.reason, F.text)
async def complain_save(msg: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    target = data.get("complain_target")
    if not target:
        await state.clear()
        await msg.answer("Что-то пошло не так. /start", reply_markup=kb_main())
        return
    reason = "" if msg.text.strip() == "-" else msg.text.strip()[:300]
    cid = add_complaint(msg.from_user.id, int(target), reason)
    # Также проставляем дизлайк, чтобы анкета больше не показывалась
    add_reaction(msg.from_user.id, int(target), "dislike")

    # Уведомляем админов
    text_admin = (
        f"🚨 Жалоба #{cid}\n"
        f"От: <code>{msg.from_user.id}</code>\n"
        f"На: <code>{target}</code>\n"
        f"Причина: {reason or '—'}\n\n"
        f"Команды: /ban {target}  /skip {cid}  /show {target}"
    )
    for admin in ADMIN_IDS:
        try:
            await bot.send_message(admin, text_admin)
        except Exception as e:
            log.warning("admin notify failed: %s", e)

    await state.clear()
    await msg.answer("Спасибо, жалоба отправлена модераторам.", reply_markup=kb_main())
    # Возобновляем просмотр
    await send_next_candidate(bot, msg.from_user.id, state)


# ── Чат через бота ───────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("chat:start:"))
async def chat_start(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    partner_id = int(call.data.split(":")[2])
    me = get_user(call.from_user.id)
    them = get_user(partner_id)
    if not me or not them:
        await call.answer("Не нашёл анкету.", show_alert=True)
        return
    if not has_mutual_like(call.from_user.id, partner_id):
        await call.answer("Чат доступен только при взаимном лайке.", show_alert=True)
        return
    if them["in_chat_with"] and them["in_chat_with"] != call.from_user.id:
        await call.answer("Этот человек уже в другом чате.", show_alert=True)
        return

    set_user_field(call.from_user.id, "in_chat_with", partner_id)
    set_user_field(partner_id, "in_chat_with", call.from_user.id)
    await state.set_state(ChatMode.talking)

    try:
        await bot.send_message(
            partner_id,
            f"💬 <b>{me['name']}</b> начал(а) с тобой чат. Пиши сообщения — я их передам.",
            reply_markup=kb_chat(),
        )
        # Также включаем состояние чата у партнёра, если он сейчас не в FSM
        # (FSM-партнёра здесь не доступен, но это не критично — у нас есть
        # in_chat_with в БД, которое мы проверяем при каждом сообщении)
    except Exception as e:
        log.warning("chat start notify failed: %s", e)

    await call.message.answer(
        "💬 Чат начат. Любое сообщение я передам собеседнику. "
        "«⏹ Закончить чат» — чтобы выйти.",
        reply_markup=kb_chat(),
    )
    await call.answer()


@router.message(F.text == "⏹ Закончить чат")
async def chat_stop(msg: Message, state: FSMContext, bot: Bot) -> None:
    me = get_user(msg.from_user.id)
    if not me or not me["in_chat_with"]:
        await msg.answer("Сейчас ты не в чате.", reply_markup=kb_main())
        await state.clear()
        return
    partner_id = me["in_chat_with"]
    set_user_field(msg.from_user.id, "in_chat_with", None)
    set_user_field(partner_id, "in_chat_with", None)
    await state.clear()
    await msg.answer("Чат завершён.", reply_markup=kb_main())
    try:
        await bot.send_message(
            partner_id,
            "Собеседник вышел из чата.",
            reply_markup=kb_main(),
        )
    except Exception as e:
        log.warning("chat stop notify failed: %s", e)


# Любое сообщение, если пользователь "сидит в чате" по БД — пересылаем партнёру.
# Этот хэндлер должен идти ПОСЛЕ всех команд/кнопок, чтобы их не перехватывать.
@router.message(F.chat.type == "private")
async def chat_relay(msg: Message, bot: Bot) -> None:
    me = get_user(msg.from_user.id)
    if not me or not me["in_chat_with"]:
        # Если не в чате — это просто непонятное сообщение, мягко отвечаем
        if me:
            await msg.answer(
                "Не понял. Открой меню кнопками снизу или /start.",
                reply_markup=kb_main(),
            )
        else:
            await msg.answer("Сначала /start — заполним анкету.")
        return
    partner_id = me["in_chat_with"]
    try:
        # Пересылаем как «копию», подписав именем — анонимности «через бота» хватит
        prefix = f"<b>{me['name']}</b>:\n"
        if msg.text:
            await bot.send_message(partner_id, prefix + msg.text)
        elif msg.photo:
            await bot.send_photo(partner_id, msg.photo[-1].file_id,
                                 caption=prefix + (msg.caption or ""))
        elif msg.voice:
            await bot.send_voice(partner_id, msg.voice.file_id, caption=prefix.strip())
        elif msg.video:
            await bot.send_video(partner_id, msg.video.file_id,
                                 caption=prefix + (msg.caption or ""))
        elif msg.sticker:
            await bot.send_message(partner_id, prefix + "(стикер)")
            await bot.send_sticker(partner_id, msg.sticker.file_id)
        elif msg.document:
            await bot.send_document(partner_id, msg.document.file_id,
                                    caption=prefix + (msg.caption or ""))
        else:
            await msg.answer("Этот тип сообщения я пока пересылать не умею.")
    except Exception as e:
        log.warning("relay failed: %s", e)
        await msg.answer("Не удалось доставить — возможно, собеседник заблокировал бота.")


# ── Админка ──────────────────────────────────────────────────────────────────

def is_admin(uid: int) -> bool:
    return uid in ADMIN_IDS


@router.message(Command("ban"))
async def cmd_ban(msg: Message) -> None:
    if not is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await msg.answer("Использование: /ban <tg_id>")
        return
    target = int(parts[1])
    if not get_user(target):
        await msg.answer("Пользователь не найден.")
        return
    set_user_field(target, "is_banned", 1)
    set_user_field(target, "is_active", 0)
    with db() as cur:
        cur.execute("UPDATE complaints SET handled = 1 WHERE to_id = ?", (target,))
    await msg.answer(f"✅ Пользователь {target} забанен.")


@router.message(Command("skip"))
async def cmd_skip(msg: Message) -> None:
    """Закрыть жалобу без бана."""
    if not is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await msg.answer("Использование: /skip <complaint_id>")
        return
    cid = int(parts[1])
    with db() as cur:
        cur.execute("UPDATE complaints SET handled = 1 WHERE id = ?", (cid,))
    await msg.answer(f"Жалоба #{cid} закрыта.")


@router.message(Command("show"))
async def cmd_show(msg: Message) -> None:
    """Показать анкету пользователя по tg_id."""
    if not is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await msg.answer("Использование: /show <tg_id>")
        return
    u = get_user(int(parts[1]))
    if not u:
        await msg.answer("Не найден.")
        return
    open_complaints = count_open_complaints(u["tg_id"])
    cap = (
        f"{profile_caption(u)}\n\n"
        f"tg_id: <code>{u['tg_id']}</code>\n"
        f"banned: {bool(u['is_banned'])} | active: {bool(u['is_active'])}\n"
        f"открытых жалоб: {open_complaints}"
    )
    await msg.answer_photo(u["photo_id"], caption=cap)


@router.message(Command("complaints"))
async def cmd_complaints(msg: Message) -> None:
    """Список последних 10 необработанных жалоб."""
    if not is_admin(msg.from_user.id):
        return
    with db() as cur:
        cur.execute(
            """
            SELECT id, from_id, to_id, reason, created_at
              FROM complaints WHERE handled = 0
             ORDER BY id DESC LIMIT 10
            """
        )
        rows = cur.fetchall()
    if not rows:
        await msg.answer("Открытых жалоб нет 🎉")
        return
    lines = [
        f"#{r['id']} {r['created_at']} | {r['from_id']} → {r['to_id']} | {r['reason'] or '—'}"
        for r in rows
    ]
    await msg.answer("Открытые жалобы:\n" + "\n".join(lines))


@router.message(Command("stats"))
async def cmd_stats(msg: Message) -> None:
    if not is_admin(msg.from_user.id):
        return
    with db() as cur:
        cur.execute("SELECT COUNT(*) c FROM users")
        users_total = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) c FROM users WHERE is_active = 1 AND is_banned = 0")
        users_active = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) c FROM matches")
        matches_total = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) c FROM complaints WHERE handled = 0")
        complaints_open = cur.fetchone()["c"]
    await msg.answer(
        f"📊 Статистика\n"
        f"Пользователей: {users_total} (активных: {users_active})\n"
        f"Мэтчей: {matches_total}\n"
        f"Открытых жалоб: {complaints_open}"
    )


# ──────────────────────────────────────────────────────────────────────────────
# Точка входа
# ──────────────────────────────────────────────────────────────────────────────

async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN не задан. Получи токен у @BotFather и положи его "
            "в переменную окружения BOT_TOKEN или в .env файл."
        )
    db_init()
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    log.info("Бот запущен. Админы: %s", ADMIN_IDS or "не заданы")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Остановка бота.")
