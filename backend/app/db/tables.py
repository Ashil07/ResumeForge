"""SQLAlchemy ORM tables (stored data in docs/04-data-model.md).

ORM rows stay inside the repositories layer; services and routes work with
the Pydantic models in app/models.
"""

import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    ARRAY,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

EMBEDDING_DIM = 384  # all-MiniLM-L6-v2 (docs/components/evidence-retrieval.md)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class UserRow(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class CareerProfileRow(TimestampMixin, Base):
    """One per user: personal details. Everything else is a ProfileItemRow."""

    __tablename__ = "career_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    personal: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)


class ProfileItemRow(TimestampMixin, Base):
    """A single piece of evidence: a project, a bullet, a skill, a certification...

    `id` is the evidence_id that generated resume bullets cite (ADR 0004), so it
    is a stable, human-readable string like "proj_7f3a91c2" or "proj_7f3a91c2.b04d1".
    """

    __tablename__ = "profile_items"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(32), index=True)
    parent_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("profile_items.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str] = mapped_column(Text)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    skills: Mapped[list[str]] = mapped_column(ARRAY(String(100)), default=list)
    start_date: Mapped[str | None] = mapped_column(String(7))
    end_date: Mapped[str | None] = mapped_column(String(7))
    source: Mapped[str] = mapped_column(String(16), default="manual")
    position: Mapped[int] = mapped_column(Integer, default=0)
    # Filled in Phase 2 by the embedding service; NULL means "not embedded yet".
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM), nullable=True)


class ApplicationRow(TimestampMixin, Base):
    """One job the user is applying to (Feature G). Holds the JD and its latest analysis."""

    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    company: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str | None] = mapped_column(String(200))
    jd_text: Mapped[str] = mapped_column(Text)
    jd_hash: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    notes: Mapped[str | None] = mapped_column(Text)
    # Latest AnalysisReport (JD analysis + gap report) as JSON; NULL until analysed.
    analysis: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JDAnalysisCacheRow(Base):
    """LLM JD analyses keyed by sha256(jd_text). JD text isn't personal, so the cache is
    shared; rule-based results are not cached (they're instant)."""

    __tablename__ = "jd_analysis_cache"

    jd_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GenerationRunRow(TimestampMixin, Base):
    """One LangGraph tailoring run. Its full state lives in the LangGraph checkpointer under
    thread_id = str(id); this row is the index (owner, application, status)."""

    __tablename__ = "generation_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    # running | needs_gap_answers | in_review | approved | failed
    status: Mapped[str] = mapped_column(String(24), default="running")
    ats_total: Mapped[int | None] = mapped_column(Integer)


class ResumeVersionRow(Base):
    """One revision of a tailored resume (Feature G). Never edited after export:
    changes create a new revision. The master profile is never modified."""

    __tablename__ = "resume_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("generation_runs.id", ondelete="SET NULL")
    )
    parent_version_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    revision: Mapped[int] = mapped_column(Integer)
    origin: Mapped[str] = mapped_column(String(20))  # approved_run | user_edit
    schema_version: Mapped[int] = mapped_column(Integer, default=1)
    draft: Mapped[dict[str, Any]] = mapped_column(JSONB)
    validation: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    ats: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    profile_hash: Mapped[str] = mapped_column(String(64))
    pdf: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    docx: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    exported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
