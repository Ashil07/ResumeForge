"""Where each requirement appears in the job description text.

Feeds the Job Analysis highlighter: the frontend marks these character spans
and colours them by the requirement's gap label. Skills are found with the
taxonomy (so "Postgres" in the text marks the `postgresql` requirement);
qualifications and experience requirements are the posting's own wording,
so they are found verbatim.
"""

import re

from pydantic import BaseModel

from app.jd import taxonomy
from app.models.jd import Requirement


class Mention(BaseModel):
    start: int
    end: int
    requirement_id: str


def find_mentions(jd_text: str, requirements: list[Requirement]) -> list[Mention]:
    by_name: dict[str, str] = {}
    for r in requirements:
        if r.category in ("technical_skill", "tool", "soft_skill"):
            for name in (r.name, *r.aliases):
                by_name.setdefault(taxonomy.canonical(name), r.id)

    spans: list[Mention] = []
    for m in taxonomy.find_mentions(jd_text):
        rid = by_name.get(m.skill)
        if rid:
            spans.append(Mention(start=m.start, end=m.end, requirement_id=rid))

    # Skills the taxonomy doesn't know (e.g. found by the LLM): match the name literally.
    known = {s.requirement_id for s in spans}
    for r in requirements:
        if r.id in known:
            continue
        terms = (
            [r.name, *r.aliases]
            if r.category in ("technical_skill", "tool", "soft_skill")
            else [r.name]
        )
        for term in terms:
            if len(term) < 2:
                continue
            for m in re.finditer(rf"(?<!\w){re.escape(term)}(?!\w)", jd_text, re.I):
                spans.append(Mention(start=m.start(), end=m.end(), requirement_id=r.id))

    # Sort and drop overlaps (keep the earliest, longest span).
    spans.sort(key=lambda s: (s.start, -(s.end - s.start)))
    out: list[Mention] = []
    for s in spans:
        if not out or s.start >= out[-1].end:
            out.append(s)
    return out
