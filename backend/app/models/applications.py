import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.jd.mentions import Mention
from app.models.gaps import AnalysisReport

Status = Literal["draft", "applied", "interviewing", "offer", "rejected", "withdrawn"]


class ApplicationCreate(BaseModel):
    company: str | None = Field(default=None, max_length=200)
    role: str | None = Field(default=None, max_length=200)
    jd_text: str = Field(min_length=50, max_length=30_000)


class ApplicationUpdate(BaseModel):
    company: str | None = Field(default=None, max_length=200)
    role: str | None = Field(default=None, max_length=200)
    status: Status | None = None
    notes: str | None = Field(default=None, max_length=5000)


class ApplicationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company: str | None
    role: str | None
    status: Status
    created_at: datetime
    analyzed_at: datetime | None
    fit_percent: int | None = None


class Application(ApplicationSummary):
    jd_text: str
    notes: str | None
    analysis: AnalysisReport | None
    # Character spans of each requirement in jd_text (for the highlighter).
    jd_mentions: list[Mention] = []
