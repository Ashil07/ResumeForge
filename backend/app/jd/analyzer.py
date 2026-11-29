"""JD Intelligence entry point: nodes 1 + 2 (jd_analyzer -> requirement_extractor).

    analyze_jd(text) -> JDResult(analysis, requirements, method)

Uses the configured LLM with structured output when available and falls back
to the rule-based analyzer otherwise (or if the LLM call fails). In Phase 3
these become LangGraph nodes reading/writing TailoringState.
"""

import logging
import re
from pathlib import Path

from app.core.logging import log_failure
from app.jd import rules, taxonomy
from app.jd.requirements import extract_requirements
from app.llm.factory import get_llm
from app.models.jd import JDAnalysis, JDResult

log = logging.getLogger(__name__)

PROMPT = (Path(__file__).parents[1] / "agents" / "prompts" / "jd_analyzer.v1.md").read_text(
    encoding="utf-8"
)
MAX_JD_CHARS = 20_000


def _strip_boilerplate(text: str) -> str:
    # Cut obvious trailing company/benefits sections before sending to an LLM.
    m = re.search(r"\n\s*(benefits|perks|what we offer|equal opportunity)\b", text, re.I)
    return text[: m.start()] if m else text


async def analyze_jd(jd_text: str) -> JDResult:
    text = jd_text.strip()[:MAX_JD_CHARS]
    rule_analysis, counts = rules.analyze(text)  # also feeds weighting and the LLM merge
    warnings: list[str] = []

    llm = get_llm("extract")
    if llm is not None:
        try:
            structured = llm.with_structured_output(JDAnalysis)
            analysis = await structured.ainvoke(PROMPT.format(jd_text=_strip_boilerplate(text)))
            assert isinstance(analysis, JDAnalysis)
            analysis = merge_rule_skills(analysis, rule_analysis)
            counts = {**counts, **_count_all(text, analysis)}
            return JDResult(
                analysis=analysis,
                requirements=extract_requirements(analysis, counts),
                method="llm",
            )
        except Exception as exc:
            log_failure(log, "LLM JD analysis (using rules)", exc)
            warnings.append(
                "The AI analyzer was unavailable, so a keyword-based analysis was used."
            )

    analysis, counts = rules.analyze(text)
    if not analysis.required_skills and not analysis.preferred_skills:
        warnings.append(
            "No known skills were found in this job description. Add an LLM API key for "
            "deeper analysis, or check that the full posting was pasted."
        )
    return JDResult(
        analysis=analysis,
        requirements=extract_requirements(analysis, counts),
        method="rules",
        warnings=warnings,
    )


def merge_rule_skills(llm: JDAnalysis, rules_found: JDAnalysis) -> JDAnalysis:
    """Add known skills the keyword rules found but the LLM left out.

    LLMs often file skills mentioned under "What you'll do" as responsibilities
    rather than requirements (in testing, Gemini dropped RAG and FastAPI this way).
    The rules are high-precision for skills in the taxonomy, so their finds are safe
    to add. The LLM still decides everything the taxonomy doesn't know.
    """
    have = {
        taxonomy.canonical(p)
        for raw in llm.required_skills + llm.preferred_skills
        for p in raw.split(" or ")
    }
    extra_req = [s for s in rules_found.required_skills if s not in have]
    have |= set(extra_req)
    extra_pref = [s for s in rules_found.preferred_skills if s not in have]
    if not extra_req and not extra_pref:
        return llm
    return llm.model_copy(
        update={
            "required_skills": [*llm.required_skills, *extra_req],
            "preferred_skills": [*llm.preferred_skills, *extra_pref],
        }
    )


def _count_all(text: str, analysis: JDAnalysis) -> dict[str, int]:
    """Mention counts for LLM-found skills that the taxonomy may not know."""
    counts = {}
    for raw in analysis.required_skills + analysis.preferred_skills:
        name = taxonomy.canonical(raw.split(" or ")[0])
        counts[name] = len(
            re.findall(rf"(?<!\w){re.escape(raw.split(' or ')[0])}(?!\w)", text, re.I)
        )
    return counts
