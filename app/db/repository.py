"""DB bilan ishlash uchun yuqori darajadagi funksiyalar."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import (
    Complaint,
    Match,
    Payment,
    Reaction,
    User,
    UserPhoto,
)


# ─── Foydalanuvchilar ────────────────────────────────────────────────────────

async def get_user(s: AsyncSession, tg_id: int) -> Optional[User]:
    return await s.get(User, tg_id)


async def upsert_user(s: AsyncSession, data: dict) -> User:
    """Anketani yaratish yoki yangilash."""
    user = await s.get(User, data["tg_id"])
    if user:
        for k, v in data.items():
            setattr(user, k, v)
        user.is_active = True
    else:
        user = User(**data)
        s.add(user)
    await s.flush()
    return user


async def set_field(s: AsyncSession, tg_id: int, **fields) -> None:
    if not fields:
        return
    await s.execute(update(User).where(User.tg_id == tg_id).values(**fields))


# ─── Foto/video ──────────────────────────────────────────────────────────────

async def replace_photos(
    s: AsyncSession, user_id: int, items: Iterable[tuple[str, str]]
) -> None:
    """items = [(file_id, media_type), ...]."""
    await s.execute(delete(UserPhoto).where(UserPhoto.user_id == user_id))
    for pos, (file_id, media_type) in enumerate(items):
        s.add(
            UserPhoto(
                user_id=user_id,
                file_id=file_id,
                media_type=media_type,
                position=pos,
            )
        )


async def get_photos(s: AsyncSession, user_id: int) -> list[UserPhoto]:
    res = await s.execute(
        select(UserPhoto)
        .where(UserPhoto.user_id == user_id)
        .order_by(UserPhoto.position)
    )
    return list(res.scalars().all())


# ─── Reaksiyalar ─────────────────────────────────────────────────────────────

async def add_reaction(s: AsyncSession, from_id: int, to_id: int, kind: str) -> None:
    insert_fn = pg_insert if settings.is_postgres else sqlite_insert
    stmt = insert_fn(Reaction).values(from_id=from_id, to_id=to_id, type=kind)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Reaction.from_id, Reaction.to_id],
        set_={"type": kind},
    )
    await s.execute(stmt)


async def has_reaction(s: AsyncSession, from_id: int, to_id: int) -> Optional[str]:
    res = await s.execute(
        select(Reaction.type).where(
            Reaction.from_id == from_id, Reaction.to_id == to_id
        )
    )
    row = res.first()
    return row[0] if row else None


async def has_mutual_like(s: AsyncSession, a: int, b: int) -> bool:
    ab = await has_reaction(s, a, b)
    ba = await has_reaction(s, b, a)
    return ab in ("like", "super") and ba in ("like", "super")


async def list_recent_users(s: AsyncSession, limit: int = 20, offset: int = 0) -> list[User]:
    """Oxirgi ro'yxatdan o'tgan foydalanuvchilar (admin uchun)."""
    res = await s.execute(
        select(User)
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(res.scalars().all())


async def count_active_users(s: AsyncSession) -> int:
    """Aktiv (ban qilinmagan) foydalanuvchilar soni."""
    res = await s.execute(
        select(func.count())
        .select_from(User)
        .where(User.is_banned.is_(False))
    )
    return int(res.scalar_one() or 0)


async def reactions_today(s: AsyncSession, user_id: int) -> int:
    """Bugun (UTC) shu foydalanuvchi tomonidan qilingan reaksiyalar soni."""
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    res = await s.execute(
        select(func.count())
        .select_from(Reaction)
        .where(Reaction.from_id == user_id, Reaction.created_at >= today_start)
    )
    return int(res.scalar_one() or 0)


async def likers_of(s: AsyncSession, user_id: int) -> list[int]:
    """Bu foydalanuvchini like bosgan, lekin u hali javob bermagan kishilar.

    Premium funksiya: «Kim seni like qildi».
    """
    from sqlalchemy.orm import aliased

    R = Reaction
    R2 = aliased(Reaction)

    stmt = (
        select(R.from_id)
        .where(R.to_id == user_id, R.type.in_(["like", "super"]))
        .where(
            ~select(R2.from_id)
            .where(R2.from_id == user_id, R2.to_id == R.from_id)
            .exists()
        )
        .order_by(R.created_at.desc())
        .limit(50)
    )
    res = await s.execute(stmt)
    return list(res.scalars().all())


# ─── Mosliklar (matches) ─────────────────────────────────────────────────────

async def create_match(s: AsyncSession, a: int, b: int) -> None:
    u1, u2 = sorted((a, b))
    insert_fn = pg_insert if settings.is_postgres else sqlite_insert
    stmt = insert_fn(Match).values(user1_id=u1, user2_id=u2)
    stmt = stmt.on_conflict_do_nothing(index_elements=[Match.user1_id, Match.user2_id])
    await s.execute(stmt)


# ─── Kandidat tanlash ────────────────────────────────────────────────────────

async def find_candidate(s: AsyncSession, viewer: User) -> Optional[User]:
    """Keyingi anketa: jins/yosh/masofa/oldingi reaktsiyalarni hisobga olib."""
    stmt = (
        select(User)
        .where(User.tg_id != viewer.tg_id)
        .where(User.is_active.is_(True), User.is_banned.is_(False))
        .where(User.age >= viewer.age_min, User.age <= viewer.age_max)
        .where(
            ~select(Reaction.to_id)
            .where(Reaction.from_id == viewer.tg_id, Reaction.to_id == User.tg_id)
            .exists()
        )
    )
    if viewer.looking_for in ("male", "female"):
        stmt = stmt.where(User.gender == viewer.looking_for)
    # qarama-qarshi: kandidat ham bizni xohlasin
    stmt = stmt.where(or_(User.looking_for == "any", User.looking_for == viewer.gender))

    # Saralash: 1) bizni like qilganlar (potensial mosliklar) 2) boost-aktiv 3) tasodifiy
    now = datetime.now(timezone.utc)
    liked_us = (
        select(func.count())
        .select_from(Reaction)
        .where(
            Reaction.from_id == User.tg_id,
            Reaction.to_id == viewer.tg_id,
            Reaction.type.in_(["like", "super"]),
        )
        .scalar_subquery()
    )
    is_boosted = (User.boost_until.isnot(None)) & (User.boost_until > now)
    stmt = stmt.order_by(
        liked_us.desc(),
        is_boosted.desc(),
        func.random(),
    ).limit(1)

    res = await s.execute(stmt)
    return res.scalar_one_or_none()


# ─── Shikoyatlar ─────────────────────────────────────────────────────────────

async def add_complaint(
    s: AsyncSession, from_id: int, to_id: int, reason: str
) -> int:
    c = Complaint(from_id=from_id, to_id=to_id, reason=reason or None)
    s.add(c)
    await s.flush()
    return c.id


async def open_complaints(s: AsyncSession, limit: int = 10) -> list[Complaint]:
    res = await s.execute(
        select(Complaint).where(Complaint.handled.is_(False)).order_by(Complaint.id.desc()).limit(limit)
    )
    return list(res.scalars().all())


async def count_open_complaints_for(s: AsyncSession, tg_id: int) -> int:
    res = await s.execute(
        select(func.count())
        .select_from(Complaint)
        .where(Complaint.to_id == tg_id, Complaint.handled.is_(False))
    )
    return res.scalar_one()


async def close_complaint(s: AsyncSession, cid: int) -> None:
    await s.execute(update(Complaint).where(Complaint.id == cid).values(handled=True))


async def close_complaints_against(s: AsyncSession, tg_id: int) -> None:
    await s.execute(update(Complaint).where(Complaint.to_id == tg_id).values(handled=True))


# ─── Premium ─────────────────────────────────────────────────────────────────

async def extend_premium(s: AsyncSession, tg_id: int, days: int) -> datetime:
    user = await s.get(User, tg_id)
    if user is None:
        raise ValueError("user not found")
    now = datetime.now(timezone.utc)
    cur = user.premium_until
    # SQLite naive datetime ni aware ga aylantiramiz
    if cur is not None and cur.tzinfo is None:
        cur = cur.replace(tzinfo=timezone.utc)
    base = cur if (cur and cur > now) else now
    new = base + timedelta(days=days)
    user.premium_until = new
    return new


async def set_boost(s: AsyncSession, tg_id: int, hours: int = 24) -> datetime:
    user = await s.get(User, tg_id)
    if user is None:
        raise ValueError("user not found")
    new = datetime.now(timezone.utc) + timedelta(hours=hours)
    user.boost_until = new
    return new


async def log_payment(
    s: AsyncSession,
    user_id: int,
    product: str,
    amount: int,
    currency: str,
    provider: str,
    charge_id: Optional[str],
) -> None:
    s.add(
        Payment(
            user_id=user_id,
            product=product,
            amount=amount,
            currency=currency,
            provider=provider,
            charge_id=charge_id,
        )
    )


# ─── Statistika ──────────────────────────────────────────────────────────────

async def stats(s: AsyncSession) -> dict:
    total = await s.scalar(select(func.count()).select_from(User))
    active = await s.scalar(
        select(func.count()).select_from(User).where(User.is_active.is_(True), User.is_banned.is_(False))
    )
    matches = await s.scalar(select(func.count()).select_from(Match))
    open_c = await s.scalar(
        select(func.count()).select_from(Complaint).where(Complaint.handled.is_(False))
    )
    premium_now = await s.scalar(
        select(func.count())
        .select_from(User)
        .where(User.premium_until > datetime.now(timezone.utc))
    )
    return {
        "users_total": total or 0,
        "users_active": active or 0,
        "matches": matches or 0,
        "complaints_open": open_c or 0,
        "premium_now": premium_now or 0,
    }
