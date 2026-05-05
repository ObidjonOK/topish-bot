"""Initial schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("tg_id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("gender", sa.String(8), nullable=False),
        sa.Column("looking_for", sa.String(8), nullable=False),
        sa.Column("city", sa.String(80), nullable=False),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lon", sa.Float(), nullable=True),
        sa.Column("search_radius_km", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("age_min", sa.Integer(), nullable=False, server_default="16"),
        sa.Column("age_max", sa.Integer(), nullable=False, server_default="99"),
        sa.Column("lang", sa.String(4), nullable=False, server_default="ru"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_banned", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("in_chat_with", sa.BigInteger(), nullable=True),
        sa.Column("premium_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("boost_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_users_active_banned", "users", ["is_active", "is_banned"])
    op.create_index("ix_users_gender_looking", "users", ["gender", "looking_for"])

    op.create_table(
        "user_photos",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("users.tg_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("file_id", sa.String(256), nullable=False),
        sa.Column("media_type", sa.String(16), nullable=False, server_default="photo"),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_user_photos_user_id", "user_photos", ["user_id"])

    op.create_table(
        "reactions",
        sa.Column("from_id", sa.BigInteger(), primary_key=True),
        sa.Column("to_id", sa.BigInteger(), primary_key=True),
        sa.Column("type", sa.String(8), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_reactions_from", "reactions", ["from_id"])
    op.create_index("ix_reactions_to", "reactions", ["to_id"])

    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user1_id", sa.BigInteger(), nullable=False),
        sa.Column("user2_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint("user1_id", "user2_id", name="uq_match_pair"),
    )

    op.create_table(
        "complaints",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("from_id", sa.BigInteger(), nullable=False),
        sa.Column("to_id", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("handled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_complaints_to", "complaints", ["to_id"])

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("product", sa.String(32), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False),
        sa.Column("provider", sa.String(16), nullable=False, server_default="telegram"),
        sa.Column("charge_id", sa.String(128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("ix_payments_user", "payments", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_payments_user", table_name="payments")
    op.drop_table("payments")
    op.drop_index("ix_complaints_to", table_name="complaints")
    op.drop_table("complaints")
    op.drop_table("matches")
    op.drop_index("ix_reactions_to", table_name="reactions")
    op.drop_index("ix_reactions_from", table_name="reactions")
    op.drop_table("reactions")
    op.drop_index("ix_user_photos_user_id", table_name="user_photos")
    op.drop_table("user_photos")
    op.drop_index("ix_users_gender_looking", table_name="users")
    op.drop_index("ix_users_active_banned", table_name="users")
    op.drop_table("users")
