"""Barcha routerlarni jamlaydi."""
from aiogram import Router

from app.handlers import admin, browse, chat, language, premium, profile, registration, start


def build_router() -> Router:
    root = Router(name="root")
    # Tartib muhim: admin va premium komandalari relay'dan oldin turishi shart.
    root.include_router(language.router)
    root.include_router(start.router)
    root.include_router(registration.router)
    root.include_router(profile.router)
    root.include_router(premium.router)
    root.include_router(admin.router)
    root.include_router(browse.router)
    root.include_router(chat.router)
    return root
