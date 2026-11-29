"""TailoringState: the shared state every LangGraph node reads and writes
(docs/03-agent-workflow.md).

Values are plain JSON (model_dump(mode="json")) rather than Pydantic objects
so checkpoints stay portable across code changes. Nodes validate what they
read with the models in app/models.
"""

from typing import Any, TypedDict


class TailoringState(TypedDict, total=False):
    # inputs
    user_id: str
    application_id: str
    jd_text: str
    user_instructions: list[str]  # "one page", "focus on ML", review feedback

    # analysis (JDResult, list[Requirement], {req_id: [EvidenceHit]}, GapReport)
    jd: dict[str, Any]
    requirements: list[dict[str, Any]]
    evidence: dict[str, list[dict[str, Any]]]
    gaps: dict[str, Any]
    gaps_asked: bool
    gap_answers: list[dict[str, Any]]

    # read-only snapshot of the profile (refreshed after gap answers)
    profile: dict[str, Any]  # CareerProfile

    # generation
    plan: dict[str, Any]  # ResumePlan
    draft: dict[str, Any]  # ResumeDraft
    writer_method: str  # "llm" | "extractive"
    writer_stalled: bool  # a revision round failed; the previous AI draft was kept
    critique: dict[str, Any]  # Critique
    validation: dict[str, Any]  # ValidationReport
    ats: dict[str, Any]  # ATSReport
    round: int
    max_rounds: int
    target_score: int
    removed_bullets: list[dict[str, Any]]  # unsupported bullets dropped before review

    # outcome
    status: str  # "running" | "needs_gap_answers" | "in_review" | "approved"
