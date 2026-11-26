"""initial schema: users, career_profiles, profile_items (+ pgvector)

Revision ID: 0001
Revises:
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    ]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "career_profiles",
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("personal", postgresql.JSONB(), nullable=False),
        *_timestamps(),
    )

    op.create_table(
        "profile_items",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column(
            "parent_id",
            sa.String(64),
            sa.ForeignKey("profile_items.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("data", postgresql.JSONB(), nullable=False),
        sa.Column("skills", postgresql.ARRAY(sa.String(100)), nullable=False),
        sa.Column("start_date", sa.String(7), nullable=True),
        sa.Column("end_date", sa.String(7), nullable=True),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_profile_items_user_id", "profile_items", ["user_id"])
    op.create_index("ix_profile_items_type", "profile_items", ["type"])
    op.create_index("ix_profile_items_parent_id", "profile_items", ["parent_id"])


def downgrade() -> None:
    op.drop_table("profile_items")
    op.drop_table("career_profiles")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
