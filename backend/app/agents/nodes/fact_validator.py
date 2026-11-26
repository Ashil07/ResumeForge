"""Node 9: fact_validator — the truthfulness guard (docs/components/fact-validator.md).

Layer 1 (code, always): cited IDs exist; every number in the bullet appears in
the evidence; every known skill/tool it names appears in the evidence (or at
least in the user's skills -> partially supported).
Layer 2 (LLM judge, when configured): for AI-written bullets that pass layer 1,
a narrow "is every statement supported by THIS evidence?" check at temperature 0.
"""

import logging
import re
from pathlib import Path

from pydantic import BaseModel

from app.agents.evidence import EvidenceIndex
from app.agents.state import TailoringState
from app.core.logging import log_failure
from app.jd import taxonomy
from app.llm.factory import get_llm
from app.models.profile import CareerProfile
from app.models.resume import Bullet, ClaimCheck, ResumeDraft, ValidationReport

log = logging.getLogger(__name__)
PROMPT = (Path(__file__).parents[1] / "prompts" / "fact_validator.v1.md").read_text("utf-8")
_NUM = re.compile(r"\d+(?:[.,]\d+)*")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(text)}


def check_bullet(b: Bullet, idx: EvidenceIndex) -> ClaimCheck:
    bad_ids = [e for e in b.evidence_ids if not idx.exists(e)]
    if bad_ids:
        return ClaimCheck(
            bullet_id=b.id,
            verdict="unsupported",
            unsupported_spans=bad_ids,
            reason=f"cites evidence that isn't in your profile: {', '.join(bad_ids)}",
        )
    evidence = idx.cited_text(b.evidence_ids)

    extra_numbers = sorted(_numbers(b.text) - _numbers(evidence))
    if extra_numbers:
        return ClaimCheck(
            bullet_id=b.id,
            verdict="unsupported",
            unsupported_spans=extra_numbers,
            reason=f"number(s) {', '.join(extra_numbers)} not in the evidence",
        )

    named = {m.skill for m in taxonomy.find_mentions(b.text)}
    absent = sorted(s for s in named if not taxonomy.mentions(evidence, s))
    if absent:
        in_skills = [s for s in absent if any(taxonomy.mentions(n, s) for n in idx.skill_names)]
        not_anywhere = [s for s in absent if s not in in_skills]
        if not_anywhere:
            return ClaimCheck(
                bullet_id=b.id,
                verdict="unsupported",
                unsupported_spans=not_anywhere,
                reason=f"{', '.join(not_anywhere)} is not in your profile",
            )
        return ClaimCheck(
            bullet_id=b.id,
            verdict="partially_supported",
            unsupported_spans=in_skills,
            reason=f"{', '.join(in_skills)} is in your skills but not in this item's evidence",
        )
    return ClaimCheck(bullet_id=b.id, verdict="supported")


class _Judgement(BaseModel):
    supported: bool
    unsupported_spans: list[str] = []


async def validate_draft(
    draft: ResumeDraft, profile: CareerProfile, use_llm: bool = True
) -> ValidationReport:
    idx = EvidenceIndex(profile)
    checks = [check_bullet(b, idx) for b in draft.bullets()]

    llm = get_llm("validate") if use_llm else None
    judged = False
    if llm is not None:
        judge = llm.with_structured_output(_Judgement)
        by_id = {b.id: b for b in draft.bullets()}
        for n, c in enumerate(checks):
            b = by_id[c.bullet_id]
            if c.verdict != "supported" or b.origin != "ai":
                continue  # extractive bullets are verbatim evidence
            try:
                j = await judge.ainvoke(
                    PROMPT.format(evidence=idx.cited_text(b.evidence_ids), bullet=b.text)
                )
                judged = True
                if isinstance(j, _Judgement) and not j.supported:
                    checks[n] = ClaimCheck(
                        bullet_id=b.id,
                        verdict="unsupported",
                        layer="llm",
                        unsupported_spans=j.unsupported_spans,
                        reason="the fact checker found unsupported claims: "
                        + "; ".join(j.unsupported_spans),
                    )
            except Exception as exc:
                log_failure(log, f"LLM judge for bullet {b.id}", exc)
    return ValidationReport(checks=checks, llm_judge_used=judged)


async def fact_validator(state: TailoringState) -> TailoringState:
    report = await validate_draft(
        ResumeDraft.model_validate(state["draft"]), CareerProfile.model_validate(state["profile"])
    )
    return {"validation": report.model_dump(mode="json")}
