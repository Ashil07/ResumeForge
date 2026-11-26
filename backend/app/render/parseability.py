"""Real parseability test: read the exported PDF back like an ATS would and check
nothing was lost (docs/05-ats-scoring.md, check 3).

    score = 0.5 · headings found in order + 0.4 · bullets recovered + 0.1 · contact fields
"""

import re
from difflib import SequenceMatcher

import pymupdf

from app.models.resume import ATSCheck, ResumeDraft
from app.render.pdf import section_headings

BULLET_MATCH = 0.95


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("•", " ")).strip().lower()


def extract_pdf_text(pdf: bytes) -> str:
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def _recovered(bullet: str, text: str) -> bool:
    b = _norm(bullet)
    if b in text:
        return True
    # Fuzzy fallback: compare against a window of the same length around the best anchor.
    anchor = text.find(b[:20])
    if anchor < 0:
        return False
    window = text[anchor : anchor + len(b) + 20]
    return SequenceMatcher(None, b, window[: len(b)]).ratio() >= BULLET_MATCH


def check(draft: ResumeDraft, pdf: bytes) -> ATSCheck:
    raw = extract_pdf_text(pdf)
    text = _norm(raw)

    headings = section_headings(draft)
    pos, in_order = 0, 0
    for h in headings:
        found = text.find(h.lower(), pos)
        if found >= 0:
            in_order += 1
            pos = found
    h_score = in_order / len(headings) if headings else 1.0

    bullets = draft.bullets()
    recovered = [b.id for b in bullets if _recovered(b.text, text)]
    b_score = len(recovered) / len(bullets) if bullets else 1.0

    contact = [c for c in draft.contact if c]
    contact_found = [c for c in contact if _norm(c) in text]
    c_score = len(contact_found) / len(contact) if contact else 1.0

    score = 0.5 * h_score + 0.4 * b_score + 0.1 * c_score
    return ATSCheck(
        name="parseability",
        label="Parseability",
        score=round(score, 3),
        weight=0.15,
        details={
            "headings_in_order": f"{in_order}/{len(headings)}",
            "bullets_recovered": f"{len(recovered)}/{len(bullets)}",
            "contact_fields": f"{len(contact_found)}/{len(contact)}",
            "lost_bullets": [b.id for b in bullets if b.id not in recovered],
        },
    )
