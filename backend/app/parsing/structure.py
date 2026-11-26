"""Step 4: turn sectioned lines into a ProfileDraft — deterministically.

Phase 1 uses rules only (no LLM), so the parser is free, fast and testable.
Phase 2 can add an LLM pass for layouts these rules miss; the output contract
(ProfileDraft) stays the same. Either way the user reviews before saving.
"""

import re
from dataclasses import dataclass, field

from app.models.profile import DraftItem, Link, PersonalInfo
from app.parsing.clean import is_bullet, strip_bullet
from app.parsing.dates import find_date_range

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w/])\+?\d[\d\s().-]{7,}\d(?![\w/])")
URL = re.compile(r"(?:https?://|www\.)\S+|(?:github|linkedin|gitlab)\.com/\S+", re.I)


class IdCounter:
    def __init__(self) -> None:
        self.n = 0

    def next(self) -> str:
        self.n += 1
        return f"d{self.n}"


# --- personal ---------------------------------------------------------------


def parse_personal(header: list[str], all_text: str, summary: list[str]) -> PersonalInfo:
    email = EMAIL.search(all_text)
    phone_src = " ".join(header) or all_text
    phone = PHONE.search(phone_src)
    links = []
    for m in URL.finditer(" ".join(header) or all_text):
        url = m.group(0).rstrip(".,;)|")
        low = url.lower()
        label = "GitHub" if "github" in low else "LinkedIn" if "linkedin" in low else "Website"
        if not any(link.url == url for link in links):
            links.append(Link(label=label, url=url))

    name = None
    for line in header:
        clean = strip_bullet(line)
        if EMAIL.search(clean) or PHONE.search(clean) or URL.search(clean):
            continue
        words = clean.split()
        if 1 < len(words) <= 5 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            name = clean.title() if clean.isupper() else clean
            break

    headline = " ".join(strip_bullet(s) for s in summary)[:300] or None
    return PersonalInfo(
        name=name,
        email=email.group(0) if email else None,
        phone=phone.group(0).strip() if phone else None,
        headline=headline,
        links=links,
    )


# --- skills -----------------------------------------------------------------


def parse_skills(lines: list[str], ids: IdCounter) -> list[DraftItem]:
    items: list[DraftItem] = []
    seen: set[str] = set()
    for line in lines:
        line = strip_bullet(line)
        category = None
        if ":" in line:
            category, line = (part.strip() for part in line.split(":", 1))
        for raw in re.split(r"[,|;•·/]|\s{2,}", line):
            skill = raw.strip(" .-")
            if not skill or len(skill) > 60 or skill.lower() in seen:
                continue
            seen.add(skill.lower())
            items.append(
                DraftItem(
                    temp_id=ids.next(),
                    type="skill",
                    text=skill,
                    skills=[skill],
                    data={"category": category} if category else {},
                )
            )
    return items


# --- entries with bullets (projects, experience, education) -----------------


@dataclass
class _Entry:
    header: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)


def _group_entries(lines: list[str]) -> list[_Entry]:
    entries: list[_Entry] = []
    cur: _Entry | None = None
    for line in lines:
        if is_bullet(line):
            if cur is None:
                cur = _Entry()
                entries.append(cur)
            cur.bullets.append(strip_bullet(line))
            continue
        # A non-bullet line: either a wrapped bullet, more header, or a new entry.
        if cur and cur.bullets and line[:1].islower():
            cur.bullets[-1] += f" {line}"
        elif cur is None or cur.bullets:
            cur = _Entry(header=[line])
            entries.append(cur)
        else:
            cur.header.append(line)
    return entries


def parse_entries(
    lines: list[str], parent_type: str, bullet_type: str | None, ids: IdCounter
) -> list[DraftItem]:
    items: list[DraftItem] = []
    for entry in _group_entries(lines):
        start = end = None
        current = False
        header_parts: list[str] = []
        for h in entry.header:
            dr = find_date_range(h) if start is None else None
            if dr:
                start, end, current = dr.start, dr.end, dr.current
                if dr.remainder:
                    header_parts.append(dr.remainder)
            else:
                header_parts.append(h)
        if not header_parts and entry.bullets and bullet_type is None:
            header_parts = [entry.bullets.pop(0)]
        title = " — ".join(header_parts) or "Untitled"

        data: dict = {"current": True} if current else {}
        if bullet_type is None and entry.bullets:
            data["details"] = entry.bullets
        parent = DraftItem(
            temp_id=ids.next(),
            type=parent_type,
            text=title,
            start_date=start,
            end_date=end,
            data=data,
        )
        items.append(parent)
        if bullet_type:
            for pos, b in enumerate(entry.bullets):
                items.append(
                    DraftItem(
                        temp_id=ids.next(),
                        parent_temp_id=parent.temp_id,
                        type=bullet_type,
                        text=b,
                        position=pos,
                    )
                )
    return items


# --- simple lists (certifications, achievements, hackathons) ----------------


def parse_list(lines: list[str], item_type: str, ids: IdCounter) -> list[DraftItem]:
    merged: list[str] = []
    for line in lines:
        if merged and not is_bullet(line) and line[:1].islower():
            merged[-1] += f" {line}"
        else:
            merged.append(strip_bullet(line))
    items = []
    for pos, text in enumerate(merged):
        dr = find_date_range(text)
        items.append(
            DraftItem(
                temp_id=ids.next(),
                type=item_type,
                position=pos,
                text=(dr.remainder or text) if dr else text,
                start_date=dr.start if dr else None,
                end_date=dr.end if dr else None,
            )
        )
    return items


def tag_skills(items: list[DraftItem]) -> None:
    """Tag projects/experience/bullets with the user's own listed skills they mention."""
    names = [i.text for i in items if i.type == "skill"]
    patterns = [(n, re.compile(rf"(?<!\w){re.escape(n)}(?!\w)", re.I)) for n in names]
    for item in items:
        if item.type in ("skill", "link"):
            continue
        found = [n for n, p in patterns if p.search(item.text)]
        if found:
            item.skills = list(dict.fromkeys(item.skills + found))
