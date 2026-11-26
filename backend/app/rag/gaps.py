"""Node 4 (gap_analyzer): label each requirement Matched / Partial / Missing.

Thresholds are starting values (docs/components/evidence-retrieval.md); with
the real all-MiniLM-L6-v2 model, related-but-different evidence scores ~0.45–0.6.
"""

from app.models.gaps import EvidenceHit, GapItem, GapLabel, GapReport
from app.models.jd import Requirement

MATCH = 0.60
PARTIAL = 0.40


def label_for(score: float) -> GapLabel:
    if score >= MATCH:
        return "matched"
    if score >= PARTIAL:
        return "partial"
    return "missing"


def question_for(req: Requirement) -> str:
    """An honest, specific question. Never a suggestion to claim the skill."""
    if req.category == "qualification":
        return f"The job asks for: “{req.name}”. Does this apply to you? If yes, add the details."
    if req.category == "experience":
        return f"The job asks for: “{req.name}”. Which of your roles or projects show this?"
    alt = f" (or {', '.join(req.aliases)})" if req.aliases else ""
    return (
        f"The job asks for {req.name}{alt}. Have you used it in a project, internship, "
        "course or hackathon? If yes, briefly describe what you did."
    )


def analyze_gaps(
    requirements: list[Requirement],
    evidence: dict[str, list[EvidenceHit]],
    unembedded_items: int = 0,
) -> GapReport:
    items: list[GapItem] = []
    total = got = 0.0
    counts = {"matched": 0, "partial": 0, "missing": 0}
    for req in requirements:
        hits = evidence.get(req.id, [])
        best = hits[0].score if hits else 0.0
        label = label_for(best)
        counts[label] += 1
        total += req.weight
        got += req.weight * {"matched": 1.0, "partial": 0.5, "missing": 0.0}[label]
        items.append(
            GapItem(
                requirement=req,
                label=label,
                best_score=round(best, 3),
                evidence=hits if label != "missing" else [],
                question=question_for(req) if label == "missing" else None,
            )
        )
    return GapReport(
        items=items,
        fit_percent=round(100 * got / total) if total else 0,
        unembedded_items=unembedded_items,
        **counts,
    )
