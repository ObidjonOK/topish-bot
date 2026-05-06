"""SQLAlchemy modellar."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    tg_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(8), nullable=False)        # 'male'|'female'
    looking_for: Mapped[str] = mapped_column(String(8), nullable=False)   # 'male'|'female'|'any'
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    bio: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Geolokatsiya (ixtiyoriy)
    lat: Mapped[Optional[float]] = mapped_column(Float, default=None)
    lon: Mapped[Optional[float]] = mapped_column(Float, default=None)
    search_radius_km: Mapped[int] = mapped_column(Integer, default=0)  # 0 = cheklamasdan

    # Yosh oralig'i — qidiruv filtri
    age_min: Mapped[int] = mapped_column(Integer, default=16)
    age_max: Mapped[int] = mapped_column(Integer, default=99)

    # Til
    lang: Mapped[str] = mapped_column(String(4), default="ru")

    # Holat
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    in_chat_with: Mapped[Optional[int]] = mapped_column(BigInteger, default=None)

    # Premium
    premium_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), default=None)
    boost_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), default=None)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    photos: Mapped[List["UserPhoto"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="UserPhoto.position",
    )

    __table_args__ = (
        Index("ix_users_active_banned", "is_active", "is_banned"),
        Index("ix_users_gender_looking", "gender", "looking_for"),
    )


class UserPhoto(Base):
    """Foydalanuvchining bir nechta foto/video media."""

    __tablename__ = "user_photos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.tg_id", ondelete="CASCADE"), nullable=False
    )
    file_id: Mapped[str] = mapped_column(String(256), nullable=False)
    media_type: Mapped[str] = mapped_column(String(16), default="photo")  # photo|video|video_note
    position: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped[User] = relationship(back_populates="photos")

    __table_args__ = (Index("ix_user_photos_user_id", "user_id"),)


class Reaction(Base):
    __tablename__ = "reactions"

    from_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    to_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    type: Mapped[str] = mapped_column(String(8), nullable=False)  # 'like'|'dislike'|'super'
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_reactions_from", "from_id"),
        Index("ix_reactions_to", "to_id"),
    )


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user1_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user2_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (UniqueConstraint("user1_id", "user2_id", name="uq_match_pair"),)


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    from_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    to_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, default=None)
    handled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_complaints_to", "to_id"),)


class Payment(Base):
    """To'lov tarixi — auditing va statistika uchun."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    product: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)  # XTR yoki kopeyka
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    provider: Mapped[str] = mapped_column(String(16), default="telegram")
    charge_id: Mapped[Optional[str]] = mapped_column(String(128), default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_payments_user", "user_id"),)
