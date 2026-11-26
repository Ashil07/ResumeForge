"""Retrieval and gap-analysis contracts (docs/04-data-model.md)."""

from typing import Literal

from pydantic import BaseModel

from app.models.jd import JDResult, Requirement

GapLabel = Literal["matched", "partial", "missing"]


class EvidenceHit(BaseModel):
    evidence_id: str
    score: float  # 0..1 after boosts
    snippet: str
    item_type: str
    keyword_match: bool = False


class GapItem(BaseModel):
    requirement: Requirement
    label: GapLabel
    best_score: float
    evidence: list[EvidenceHit] = []
    question: str | None = None  # only for "missing"


class GapReport(BaseModel):
    items: list[GapItem]
    fit_percent: int  # weighted share of requirements matched (partial counts half)
    matched: int
    partial: int
    missing: int
    unembedded_items: int = 0  # profile items without vectors (search was keyword-only)


class AnalysisReport(BaseModel):
    jd: JDResult
    gaps: GapReport
