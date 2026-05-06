"""Anketani matnga o'rashda foydalaniladigan formatlar."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.db.models import User
from app.locales import t
from app.utils.geo import distance_km


def _ensure_aware(dt: datetime) -> datetime:
    """SQLite naive datetime ni UTC bilan aware ga aylantiradi."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def is_premium(user: Optional[User]) -> bool:
    if not user or not user.premium_until:
        return False
    return _ensure_aware(user.premium_until) > datetime.now(timezone.utc)


def is_boosted(user: Optional[User]) -> bool:
    if not user or not user.boost_until:
        return False
    return _ensure_aware(user.boost_until) > datetime.now(timezone.utc)


def profile_caption(u: User, viewer: Optional[User] = None, lang: str = "ru") -> str:
    bio = (u.bio or "").strip()
    badge = " 💎" if is_premium(u) else ""
    head = f"<b>{u.name}</b>{badge}, {u.age} — {u.city}"
    parts = [head]
    if viewer is not None:
        d = distance_km(viewer.lat, viewer.lon, u.lat, u.lon)
        if d is not None and d >= 0:
            parts.append(f"📍 ~{int(round(d))} km")
    if bio:
        parts.append("")
        parts.append(bio)
    return "\n".join(parts)


def humanize_dt(dt: Optional[datetime]) -> str:
    if not dt:
        return "—"
    return dt.strftime("%Y-%m-%d %H:%M UTC")
