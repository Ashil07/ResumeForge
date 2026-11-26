"""Node 12: human_review — pause for the user to approve or ask for changes.

Before pausing, any bullet the fact validator still marks unsupported is
REMOVED from the draft and listed separately. Unsupported claims never reach
the user's final resume silently (ADR 0004). This node runs again from the
top when resumed, so everything before interrupt() is idempotent.
"""

from langgraph.types import interrupt

from app.agents.state import TailoringState
from app.models.resume import ATSReport, ResumeDraft, ValidationReport


def strip_unsupported(
    draft: ResumeDraft, validation: ValidationReport
) -> tuple[ResumeDraft, list[dict]]:
    bad = {c.bullet_id: c for c in validation.unsupported}
    removed = []
    if draft.summary and draft.summary.id in bad:
        removed.append(
            {
                "bullet": draft.summary.model_dump(mode="json"),
                "reason": bad[draft.summary.id].reason,
            }
        )
        draft.summary = None
    for s in draft.sections:
        for e in s.entries:
            keep = []
            for b in e.bullets:
                if b.id in bad:
                    removed.append(
                        {"bullet": b.model_dump(mode="json"), "reason": bad[b.id].reason}
                    )
                else:
                    keep.append(b)
            e.bullets = keep
    return draft, removed


async def human_review(state: TailoringState) -> TailoringState:
    draft, removed = strip_unsupported(
        ResumeDraft.model_validate(state["draft"]),
        ValidationReport.model_validate(state["validation"]),
    )
    decision = (
        interrupt(
            {
                "type": "review",
                "ats_total": ATSReport.model_validate(state["ats"]).total,
                "removed_bullets": len(removed),
            }
        )
        or {}
    )
    update: TailoringState = {"draft": draft.model_dump(mode="json"), "removed_bullets": removed}
    if decision.get("action") == "approve":
        update["status"] = "approved"
    else:
        feedback = (decision.get("feedback") or "").strip()
        update["user_instructions"] = [
            *state.get("user_instructions", []),
            *([feedback] if feedback else []),
        ]
        update["round"] = 0  # a fresh set of revision rounds for the user's request
        update["status"] = "revising"
    return update


def route_after_review(state: TailoringState) -> str:
    return "end" if state.get("status") == "approved" else "resume_planner"
