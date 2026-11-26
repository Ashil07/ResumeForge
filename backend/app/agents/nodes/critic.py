"""Node 8: critic — judges QUALITY, never truth (that's the fact validator's job).

Deterministic checks per bullet (docs/05-ats-scoring.md, "Bullet quality"):
action verb (0.4) + measurable result (0.4) + 8–30 words (0.2), plus
repeated opening verbs. The same per-bullet score feeds the ATS scorer.
"""

import re

from app.agents.state import TailoringState
from app.models.resume import Bullet, Critique, CritiqueNote, ResumeDraft

ACTION_VERBS = set(
    """
accelerated achieved analysed analyzed architected automated benchmarked boosted built
championed cleaned coded collaborated compiled configured conducted containerised
containerized contributed converted created cut debugged decreased defined delivered deployed
designed developed devised directed drove engineered enhanced established evaluated expanded
extracted fine-tuned fixed founded generated grew guided handled identified implemented
improved increased indexed integrated introduced launched led maintained managed mentored
migrated modelled modeled monitored optimised optimized orchestrated organised organized
parsed performed piloted planned presented processed produced profiled programmed prototyped
published raised reduced refactored researched resolved restructured revamped scaled scraped
secured served shipped simplified solved spearheaded streamlined structured supported
surveyed taught tested trained transformed tuned unified upgraded validated visualised
visualized won wrote
""".split()
)
_NUMBER = re.compile(r"\d")


def bullet_quality(b: Bullet) -> tuple[float, list[tuple[str, str]]]:
    words = b.text.split()
    first = words[0].lower().strip(",.:;") if words else ""
    verb = first in ACTION_VERBS or (first.endswith("ed") and len(first) > 4)
    number = bool(_NUMBER.search(b.text))
    length_ok = 8 <= len(words) <= 30
    issues = []
    if not verb:
        issues.append(("No action verb", "Start with a strong past-tense verb (Built, Reduced…)."))
    if not number:
        issues.append(
            ("No measurable result", "Add a number IF your profile has one (users, %, time saved).")
        )
    if not length_ok:
        issues.append(("Length", "Keep bullets between 8 and 30 words."))
    return 0.4 * verb + 0.4 * number + 0.2 * length_ok, issues


def critique_draft(draft: ResumeDraft) -> Critique:
    bullets = [b for s in draft.sections for e in s.entries for b in e.bullets]
    if not bullets:
        return Critique(quality_score=0.0, notes=[])
    notes: list[CritiqueNote] = []
    scores = []
    openers: dict[str, int] = {}
    for b in bullets:
        score, issues = bullet_quality(b)
        scores.append(score)
        notes += [CritiqueNote(bullet_id=b.id, issue=i, suggestion=s) for i, s in issues]
        opener = b.text.split()[0].lower() if b.text.split() else ""
        openers[opener] = openers.get(opener, 0) + 1
    for verb, n in openers.items():
        if n >= 3:
            notes.append(
                CritiqueNote(
                    bullet_id="*",
                    issue="Repeated opening verb",
                    suggestion=f"'{verb}' starts {n} bullets; vary the verbs.",
                )
            )
    return Critique(quality_score=round(sum(scores) / len(scores), 3), notes=notes)


async def critic(state: TailoringState) -> TailoringState:
    draft = ResumeDraft.model_validate(state["draft"])
    return {"critique": critique_draft(draft).model_dump(mode="json")}
