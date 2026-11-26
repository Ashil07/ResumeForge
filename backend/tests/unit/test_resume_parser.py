from io import BytesIO
from pathlib import Path

import pymupdf as fitz
import pytest
from docx import Document

from app.core.errors import ParseError, UnsupportedFileError
from app.parsing.clean import clean_lines
from app.parsing.resume_parser import parse_resume, parse_text
from app.parsing.sections import heading_of

SAMPLE = (Path(__file__).parent.parent / "fixtures" / "sample_resume.txt").read_text("utf-8")


def _by_type(draft, t):
    return [i for i in draft.items if i.type == t]


# --- building blocks ---------------------------------------------------------


@pytest.mark.parametrize(
    ("line", "section"),
    [
        ("EXPERIENCE", "experience"),
        ("Technical Skills:", "skills"),
        ("Awards & Achievements", "achievements"),
        ("Projects", "projects"),
        ("Built projects with Python", None),
        ("• Projects", None),
    ],
)
def test_heading_detection(line, section):
    assert heading_of(line) == section


def test_clean_lines_normalises_bullets_and_hyphenation():
    lines = clean_lines("▪ Built a pipe-\nline\n- second item\nPage 2 of 3\n\nﬁnal")
    assert lines == ["• Built a pipeline", "• second item", "final"]


# --- whole resume ----------------------------------------------------------------


def test_parse_text_structures_sample_resume():
    draft = parse_text(SAMPLE)

    assert draft.personal.name == "Priya Sharma"
    assert draft.personal.email == "priya.sharma@example.com"
    assert draft.personal.phone == "+91 98765 43210"
    assert {link.label for link in draft.personal.links} == {"GitHub", "LinkedIn"}
    assert draft.personal.headline.startswith("Final-year CS student")
    assert set(draft.sections_found) >= {"education", "skills", "experience", "projects"}

    skills = {i.text for i in _by_type(draft, "skill")}
    assert {"Python", "FastAPI", "Docker", "ChromaDB", "LangChain"} <= skills

    (edu,) = _by_type(draft, "education")
    assert "B.Tech" in edu.text
    assert (edu.start_date, edu.end_date) == ("2022-08", "2026-05")
    assert edu.data["details"] == ["CGPA: 8.7/10"]

    (exp,) = _by_type(draft, "experience")
    assert exp.text == "AI Intern — Acme Analytics"
    assert (exp.start_date, exp.end_date) == ("2025-06", "2025-08")
    exp_bullets = [
        b for b in _by_type(draft, "experience_bullet") if b.parent_temp_id == exp.temp_id
    ]
    assert len(exp_bullets) == 2
    # wrapped line was re-joined into the first bullet
    assert exp_bullets[0].text.endswith("cutting answer lookup time by 60%")
    assert {"LangChain", "ChromaDB"} <= set(exp_bullets[0].skills)

    (proj,) = _by_type(draft, "project")
    assert proj.text.startswith("Study Buddy")
    assert proj.start_date == "2024" and proj.data.get("current") is True
    assert len(_by_type(draft, "project_bullet")) == 2

    assert len(_by_type(draft, "certification")) == 2
    assert _by_type(draft, "achievement")[0].text.startswith("Winner, Smart India Hackathon")
    assert draft.warnings == []


def test_text_without_headings_warns():
    draft = parse_text("Some Person\nsome text without any structure at all here")
    assert any("section headings" in w for w in draft.warnings)


# --- file formats --------------------------------------------------------------


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in text.splitlines():
        page.insert_text((50, y), line, fontsize=9)
        y += 12
        if y > 800:
            page = doc.new_page()
            y = 50
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        if line.startswith("• "):
            doc.add_paragraph(line[2:], style="List Bullet")
        else:
            doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_parse_pdf():
    # insert_text can't render "•"/"–" with the base font; use ASCII equivalents.
    ascii_sample = SAMPLE.replace("•", "-").replace("–", "-").replace("—", "-")
    draft = parse_resume("resume.pdf", _make_pdf(ascii_sample))
    assert draft.personal.email == "priya.sharma@example.com"
    assert len(_by_type(draft, "experience_bullet")) == 2
    assert len(_by_type(draft, "project")) == 1


def test_parse_docx_uses_list_styles_as_bullets():
    draft = parse_resume("resume.docx", _make_docx(SAMPLE))
    assert draft.personal.name == "Priya Sharma"
    assert len(_by_type(draft, "project_bullet")) == 2


def test_unsupported_file_type():
    with pytest.raises(UnsupportedFileError):
        parse_resume("resume.txt", b"hello")


def test_corrupt_pdf():
    with pytest.raises(ParseError):
        parse_resume("resume.pdf", b"%PDF-1.7 garbage")


def test_empty_pdf_is_reported_as_scanned():
    doc = fitz.open()
    doc.new_page()
    with pytest.raises(ParseError, match="No readable text"):
        parse_resume("scan.pdf", doc.tobytes())
