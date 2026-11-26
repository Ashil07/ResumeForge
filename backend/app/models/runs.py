import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RunStatus = Literal["running", "needs_gap_answers", "in_review", "approved", "failed"]


class GenerateRequest(BaseModel):
    instructions: list[str] = Field(default_factory=list, max_length=10)
    max_rounds: int = Field(default=3, ge=1, le=5)
    target_score: int = Field(default=80, ge=0, le=100)


class GapAnswer(BaseModel):
    requirement_id: str
    name: str = Field(max_length=100)
    has_experience: bool
    details: str | None = Field(default=None, max_length=1000)
    # Attach the new fact as a bullet under one of your projects/experience (optional).
    parent_id: str | None = None


class ReviewDecision(BaseModel):
    action: Literal["approve", "revise"]
    feedback: str | None = Field(default=None, max_length=1000)


class ResumeRequest(BaseModel):
    gap_answers: list[GapAnswer] | None = None
    review: ReviewDecision | None = None


class RunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    application_id: uuid.UUID
    status: RunStatus
    ats_total: int | None
    created_at: datetime
    updated_at: datetime


class RunView(RunSummary):
    pending: dict[str, Any] | None = None  # the interrupt payload awaiting the user
    round: int = 0
    writer_method: str | None = None
    instructions: list[str] = []
    gaps: dict[str, Any] | None = None
    plan_notes: list[str] = []
    draft: dict[str, Any] | None = None
    validation: dict[str, Any] | None = None
    critique: dict[str, Any] | None = None
    ats: dict[str, Any] | None = None
    removed_bullets: list[dict[str, Any]] = []
