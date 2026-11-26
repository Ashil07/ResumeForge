"""Step 3: split clean lines into resume sections using a heading dictionary."""

import re

from app.parsing.clean import is_bullet

HEADINGS: dict[str, tuple[str, ...]] = {
    "summary": (
        "summary",
        "profile",
        "professional summary",
        "profile summary",
        "about me",
        "objective",
        "career objective",
        "about",
    ),
    "education": (
        "education",
        "academic background",
        "academics",
        "education and training",
        "academic qualifications",
        "educational qualifications",
    ),
    "skills": (
        "skills",
        "technical skills",
        "core skills",
        "key skills",
        "skills and tools",
        "technologies",
        "tech stack",
        "competencies",
        "core competencies",
        "tools",
        "skills and technologies",
        "technical proficiencies",
    ),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "employment history",
        "work history",
        "internships",
        "internship",
        "internship experience",
        "relevant experience",
    ),
    "projects": (
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
        "selected projects",
        "project experience",
        "major projects",
    ),
    "certifications": (
        "certifications",
        "certificates",
        "certification",
        "licenses and certifications",
        "courses and certifications",
        "courses",
    ),
    "achievements": (
        "achievements",
        "awards",
        "honors",
        "honours",
        "accomplishments",
        "awards and achievements",
        "honors and awards",
        "awards and honors",
    ),
    "hackathons": (
        "hackathons",
        "competitions",
        "hackathons and competitions",
    ),
}
_LOOKUP = {phrase: section for section, phrases in HEADINGS.items() for phrase in phrases}


def heading_of(line: str) -> str | None:
    """Return the canonical section name if this line is a section heading."""
    if is_bullet(line) or len(line) > 45:
        return None
    norm = line.lower().replace("&", " and ")
    norm = re.sub(r"[^a-z ]", " ", norm)
    norm = " ".join(norm.split())
    if not norm or len(norm.split()) > 5:
        return None
    return _LOOKUP.get(norm)


def split_sections(lines: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """Return (header lines before the first heading, {section: lines})."""
    header: list[str] = []
    sections: dict[str, list[str]] = {}
    current: list[str] = header
    for line in lines:
        section = heading_of(line)
        if section:
            current = sections.setdefault(section, [])
        else:
            current.append(line)
    return header, sections
