"""FSM holatlari."""
from aiogram.fsm.state import State, StatesGroup


class Lang(StatesGroup):
    choose = State()


class Reg(StatesGroup):
    name = State()
    phone = State()
    gender = State()
    age = State()
    looking_for = State()
    city = State()
    geo = State()
    bio = State()
    photos = State()


class Browse(StatesGroup):
    viewing = State()


class ChatMode(StatesGroup):
    talking = State()


class Complain(StatesGroup):
    reason = State()


class EditField(StatesGroup):
    waiting = State()
    photos = State()
