"""Node 2 (requirement_extractor): JDAnalysis -> deduplicated, weighted checklist.

Deterministic on purpose (docs/components/jd-intelligence.md): whatever
produced the analysis (LLM or rules), the checklist is built by the same code.
"""

from app.jd import taxonomy
from app.models.jd import Category, JDAnalysis, Requirement

WEIGHT = {"required": 1.0, "preferred": 0.5}
FREQUENT_MENTION_BOOST = 1.2  # mentioned 3+ times in the JD


def extract_requirements(
    analysis: JDAnalysis, mention_counts: dict[str, int] | None = None
) -> list[Requirement]:
    counts = mention_counts or {}
    reqs: list[Requirement] = []
    seen: set[str] = set()

    def add(name: str, priority: str, category: Category, aliases: list[str] | None = None):
        key = f"{category}:{name}"
        if not name or key in seen:
            return
        seen.add(key)
        weight = WEIGHT[priority]
        if counts.get(name, 0) >= 3:
            weight = round(weight * FREQUENT_MENTION_BOOST, 2)
        reqs.append(
            Requirement(
                id=f"r{len(reqs) + 1}",
                name=name,
                aliases=aliases or [],
                priority=priority,
                category=category,
                weight=weight,
            )
        )

    for priority, raw_list in (
        ("required", analysis.required_skills),
        ("preferred", analysis.preferred_skills),
    ):
        for raw in raw_list:
            for part in _split_alternatives(raw):
                name = taxonomy.canonical(part[0])
                if f"technical_skill:{name}" in seen or f"tool:{name}" in seen:
                    continue  # already required; don't add again as preferred
                category = taxonomy.category_of(name) or "technical_skill"
                if category not in ("technical_skill", "tool", "soft_skill"):
                    category = "technical_skill"
                aliases = [taxonomy.canonical(a) for a in part[1:]]
                add(name, priority, category, aliases)  # type: ignore[arg-type]

    for q in analysis.qualifications:
        add(q.strip(), "required", "qualification")
    for e in analysis.experience_requirements:
        add(e.strip(), "required", "experience")
    return reqs


def _split_alternatives(raw: str) -> list[list[str]]:
    """'LangChain or LangGraph' -> [['LangChain', 'LangGraph']] (one requirement, alias);
    'Python, SQL' -> [['Python'], ['SQL']]."""
    out = []
    for chunk in raw.replace(";", ",").split(","):
        options = [o.strip() for o in chunk.replace(" / ", " or ").split(" or ") if o.strip()]
        if options:
            out.append(options)
    return out
