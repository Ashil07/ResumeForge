"""Resume import: PDF/DOCX bytes -> ProfileDraft (docs/components/resume-parser.md).

    extract_text  ->  clean_lines  ->  split_sections  ->  structure  ->  ProfileDraft

The draft is returned to the user for review; it is never saved automatically.
"""

from app.core.errors import ParseError
from app.models.profile import ProfileDraft
from app.parsing.clean import clean_lines
from app.parsing.extract import extract_text
from app.parsing.sections import split_sections
from app.parsing.structure import (
    IdCounter,
    parse_entries,
    parse_list,
    parse_personal,
    parse_skills,
    tag_skills,
)

MIN_TEXT_CHARS = 50


def parse_resume(filename: str, content: bytes) -> ProfileDraft:
    text = extract_text(filename, content)
    if len(text.strip()) < MIN_TEXT_CHARS:
        raise ParseError(
            "No readable text found. If this is a scanned PDF, export it with "
            "a text layer or fill in your profile manually (OCR is future scope)."
        )
    return parse_text(text)


def parse_text(text: str) -> ProfileDraft:
    lines = clean_lines(text)
    header, sections = split_sections(lines)
    ids = IdCounter()
    warnings: list[str] = []

    personal = parse_personal(header, text, sections.get("summary", []))
    items = [
        *parse_entries(sections.get("education", []), "education", None, ids),
        *parse_skills(sections.get("skills", []), ids),
        *parse_entries(sections.get("experience", []), "experience", "experience_bullet", ids),
        *parse_entries(sections.get("projects", []), "project", "project_bullet", ids),
        *parse_list(sections.get("certifications", []), "certification", ids),
        *parse_list(sections.get("achievements", []), "achievement", ids),
        *parse_list(sections.get("hackathons", []), "hackathon", ids),
    ]
    tag_skills(items)

    if not sections:
        warnings.append(
            "No standard section headings were found (e.g. 'Experience', 'Projects'). "
            "Please check every item carefully or add them manually."
        )
    if not personal.email:
        warnings.append("No email address was found.")
    if not personal.name:
        warnings.append("Couldn't detect your name; please fill it in.")

    return ProfileDraft(
        personal=personal,
        items=items,
        warnings=warnings,
        sections_found=list(sections),
    )
