"""Node 10: ats_scorer — the estimated ATS compatibility score, computed in code
(ADR 0005, docs/05-ats-scoring.md). Same draft + JD => same score.

Parseability needs the rendered PDF (Phase 4). Until then it is reported as
"not measured" and the other weights are renormalised.
"""

import asyncio
import re

from app.agents.nodes.critic import bullet_quality
from app.agents.state import TailoringState
from app.jd import taxonomy
from app.models.gaps import GapReport
from app.models.jd import JDResult, Requirement
from app.models.resume import ATSCheck, ATSReport, ResumeDraft
from app.rag.embeddings import cosine, get_embedder

SKILL_CATS = ("technical_skill", "tool", "soft_skill")
WEIGHTS = {
    "keyword_match": 0.35,
    "semantic_relevance": 0.20,
    "parseability": 0.15,
    "structure": 0.15,
    "bullet_quality": 0.10,
    "stuffing_guard": 0.05,
}


def keyword_check(text: str, reqs: list[Requirement]) -> tuple[float, list[Requirement]]:
    skill_reqs = [r for r in reqs if r.category in SKILL_CATS]
    if not skill_reqs:
        return 1.0, []
    missing = [
        r for r in skill_reqs if not any(taxonomy.mentions(text, n) for n in [r.name, *r.aliases])
    ]
    total = sum(r.weight for r in skill_reqs)
    return (total - sum(r.weight for r in missing)) / total, missing


def structure_check(draft: ResumeDraft, target_words: int) -> tuple[float, dict]:
    words = len(draft.plain_text().split())
    dated = [e for s in draft.sections if s.name in ("Experience", "Education") for e in s.entries]
    checks = {
        "name present": bool(draft.name),
        "email present": any("@" in c for c in draft.contact),
        "phone present": any(re.search(r"\d{7,}", re.sub(r"\D", "", c)) for c in draft.contact),
        "has experience or projects": any(
            s.name in ("Experience", "Projects") and s.entries for s in draft.sections
        ),
        "dates on experience/education": all(e.dates for e in dated) if dated else True,
        "length within target": words <= target_words * 1.3,
    }
    return sum(checks.values()) / len(checks), {"checks": checks, "words": words}


def stuffing_check(draft: ResumeDraft, reqs: list[Requirement]) -> tuple[float, dict]:
    body = "\n".join(b.text for b in draft.bullets())  # the skills line doesn't count
    over = {}
    for r in reqs:
        if r.category not in SKILL_CATS:
            continue
        n = sum(
            len(re.findall(rf"(?<!\w){re.escape(t)}(?!\w)", body, re.I))
            for t in [r.name, *r.aliases]
        )
        if n > 3:
            over[r.name] = n
    excess = sum(n - 3 for n in over.values())
    return 1 - min(1.0, excess / 5), {"repeated": over}


async def score(
    draft: ResumeDraft,
    jd: JDResult,
    reqs: list[Requirement],
    gaps: GapReport | None,
    target_words: int,
) -> ATSReport:
    text = draft.plain_text()
    kw, missing = keyword_check(text, reqs)

    jd_core = " ".join([*jd.analysis.responsibilities, *(r.name for r in reqs)])
    rv, jv = await asyncio.to_thread(get_embedder().embed, [text, jd_core or jd.analysis.title])
    sem = min(max((cosine(rv, jv) - 0.30) / 0.45, 0.0), 1.0)

    struct, struct_details = structure_check(draft, target_words)
    bullets = [b for s in draft.sections for e in s.entries for b in e.bullets]
    bq = sum(bullet_quality(b)[0] for b in bullets) / len(bullets) if bullets else 0.0
    stuff, stuff_details = stuffing_check(draft, reqs)

    checks = [
        ATSCheck(
            name="keyword_match",
            label="Keyword & skill match",
            score=round(kw, 3),
            weight=WEIGHTS["keyword_match"],
            details={"missing": [r.name for r in missing]},
        ),
        ATSCheck(
            name="semantic_relevance",
            label="Semantic relevance",
            score=round(sem, 3),
            weight=WEIGHTS["semantic_relevance"],
        ),
        ATSCheck(
            name="parseability",
            label="Parseability",
            score=None,
            weight=WEIGHTS["parseability"],
            details={"note": "Measured on the exported PDF (Phase 4)"},
        ),
        ATSCheck(
            name="structure",
            label="Structure & format",
            score=round(struct, 3),
            weight=WEIGHTS["structure"],
            details=struct_details,
        ),
        ATSCheck(
            name="bullet_quality",
            label="Bullet quality",
            score=round(bq, 3),
            weight=WEIGHTS["bullet_quality"],
        ),
        ATSCheck(
            name="stuffing_guard",
            label="Keyword-stuffing guard",
            score=round(stuff, 3),
            weight=WEIGHTS["stuffing_guard"],
            details=stuff_details,
        ),
    ]
    measured = [c for c in checks if c.score is not None]
    total = round(100 * sum(c.weight * c.score for c in measured) / sum(c.weight for c in measured))

    labels = {g.requirement.id: g for g in gaps.items} if gaps else {}
    fixes = []
    for r in missing:
        g = labels.get(r.id)
        if g and g.label != "missing" and g.evidence:
            fixes.append(f"Mention {r.name}: your profile shows it ({g.evidence[0].snippet[:80]}).")
        elif r.priority == "required":
            fixes.append(
                f"The job requires {r.name} and your profile has no evidence of it. "
                "Add it to your profile only if it's true."
            )
    for name, ok in struct_details["checks"].items():
        if not ok:
            fixes.append(f"Structure: {name} is missing or off.")
    if stuff_details["repeated"]:
        fixes.append("Reduce repetition of: " + ", ".join(stuff_details["repeated"]))
    return ATSReport(
        total=total, checks=checks, missing_keywords=[r.name for r in missing], fixes=fixes
    )


async def ats_scorer(state: TailoringState) -> TailoringState:
    from app.models.resume import ResumePlan

    report = await score(
        ResumeDraft.model_validate(state["draft"]),
        JDResult.model_validate(state["jd"]),
        [Requirement.model_validate(r) for r in state["requirements"]],
        GapReport.model_validate(state["gaps"]) if state.get("gaps", {}).get("items") else None,
        ResumePlan.model_validate(state["plan"]).target_words,
    )
    return {"ats": report.model_dump(mode="json")}


def with_check(report: ATSReport, new: ATSCheck) -> ATSReport:
    """Replace one check (e.g. parseability after export) and recompute the total."""
    checks = [new if c.name == new.name else c for c in report.checks]
    measured = [c for c in checks if c.score is not None]
    total = round(100 * sum(c.weight * c.score for c in measured) / sum(c.weight for c in measured))
    fixes = [f for f in report.fixes if not f.startswith("Parseability")]
    if new.name == "parseability" and new.score is not None and new.score < 1:
        fixes.append(f"Parseability: some content didn't survive PDF extraction ({new.details}).")
    return report.model_copy(update={"checks": checks, "total": total, "fixes": fixes})
