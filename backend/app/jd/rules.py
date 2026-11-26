"""Rule-based JD analyzer: the no-LLM fallback for node 1 (jd_analyzer).

Reads section headings ("Requirements", "Nice to have", ...) and line cues
("is a plus", "preferred") to decide required vs preferred, and finds skills
with the taxonomy. Free, instant and deterministic, but it only knows the
skills in skills.json; the LLM analyzer can find anything.
"""

import re
from collections import Counter

from app.jd import taxonomy
from app.models.jd import JDAnalysis, Seniority
from app.parsing.clean import clean_lines, strip_bullet

_BOILERPLATE = re.compile(
    r"^(about (us|the company)|who we are|benefits|perks|what we offer|why join|"
    r"equal opportunity|eeo|compensation|salary|how to apply)\b",
    re.I,
)
_REQUIRED_HEAD = re.compile(
    r"^(requirements?|qualifications?|must[- ]haves?|what you('ll)? need|who you are|"
    r"skills( required)?|required skills|minimum qualifications|basic qualifications|"
    r"what we('re)? look(ing)? for|eligibility)\b",
    re.I,
)
_PREFERRED_HEAD = re.compile(
    r"^(nice[- ]to[- ]haves?|preferred( qualifications| skills)?|bonus( points)?|"
    r"good[- ]to[- ]haves?|pluses|extra credit)\b",
    re.I,
)
_RESP_HEAD = re.compile(
    r"^(responsibilities|key responsibilities|what you('ll)? do|the role|your role|"
    r"role overview|day[- ]to[- ]day|job description)\b",
    re.I,
)
_PREFERRED_CUE = re.compile(
    r"\b(is a plus|are a plus|a plus|preferred|nice to have|good to have|bonus|"
    r"advantageous|desirable|familiarity with)\b",
    re.I,
)
_DEGREE = re.compile(
    r"\b(b\.?\s?tech|b\.?e\b|bachelor'?s?|master'?s?|m\.?\s?tech|m\.?sc|b\.?sc|ph\.?d|"
    r"degree|cgpa|gpa|graduat(e|ing)|pursuing|final[- ]year|certification required)\b",
    re.I,
)
_YEARS = re.compile(r"\b\d+\s*(\+|-\s*\d+)?\s*(years?|yrs?)\b", re.I)
_TITLE_HINT = re.compile(
    r"\b(intern(ship)?|engineer|developer|analyst|scientist|designer|manager|architect)\b", re.I
)


def _heading_kind(line: str) -> str | None:
    if len(line) > 60 or line.startswith("• "):
        return None
    text = line.rstrip(":").strip()
    for kind, pat in (
        ("boilerplate", _BOILERPLATE),
        ("preferred", _PREFERRED_HEAD),
        ("required", _REQUIRED_HEAD),
        ("responsibilities", _RESP_HEAD),
    ):
        if pat.match(text):
            return kind
    return None


def _seniority(text: str) -> Seniority:
    low = text.lower()
    if re.search(r"\bintern(ship)?s?\b", low):
        return "intern"
    if re.search(r"\b(senior|lead|principal|staff)\b", low):
        return "senior"
    years = [
        int(m.group(0).split()[0].rstrip("+-"))
        for m in _YEARS.finditer(low)
        if m.group(0).split()[0].rstrip("+-").isdigit()
    ]
    if years and max(years) >= 3:
        return "mid"
    if re.search(r"\b(junior|entry[- ]level|fresher|graduate|new grad|0\s*-\s*[12] years)\b", low):
        return "entry"
    return "unknown"


def analyze(jd_text: str) -> tuple[JDAnalysis, dict[str, int]]:
    """Return the analysis and per-skill mention counts (used for weighting)."""
    lines = clean_lines(jd_text)
    title = next((ln for ln in lines[:5] if _TITLE_HINT.search(ln) and len(ln) < 80), None)
    title = title or (lines[0][:80] if lines else "Untitled role")

    required: dict[str, None] = {}
    preferred: dict[str, None] = {}
    counts: Counter[str] = Counter()
    responsibilities: list[str] = []
    qualifications: list[str] = []
    experience: list[str] = []

    section = "general"
    for line in lines:
        kind = _heading_kind(line)
        if kind:
            section = kind
            continue
        if section == "boilerplate":
            continue
        text = strip_bullet(line)
        found = taxonomy.find_mentions(text)
        for m in found:
            counts[m.skill] += 1
        line_preferred = section == "preferred" or bool(_PREFERRED_CUE.search(text))
        for m in found:
            if line_preferred:
                preferred.setdefault(m.skill)
            else:
                required.setdefault(m.skill)

        if _DEGREE.search(text) and len(text) < 200:
            qualifications.append(text)
        elif _YEARS.search(text) and section != "responsibilities":
            experience.append(text)
        elif section == "responsibilities" and len(text) > 15:
            responsibilities.append(text)

    # Required wins if a skill is both required somewhere and "a plus" elsewhere.
    preferred_only = [s for s in preferred if s not in required]
    analysis = JDAnalysis(
        title=strip_bullet(title),
        seniority=_seniority(jd_text),
        responsibilities=responsibilities[:15],
        required_skills=list(required),
        preferred_skills=preferred_only,
        qualifications=qualifications[:5],
        experience_requirements=experience[:5],
        keywords=[s for s, _ in counts.most_common(25)],
    )
    return analysis, dict(counts)
