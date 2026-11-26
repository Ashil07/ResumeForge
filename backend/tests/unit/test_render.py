from io import BytesIO

from docx import Document

from app.models.resume import ResumeDraft
from app.render.docx import render_docx
from app.render.parseability import check, extract_pdf_text
from app.render.pdf import render_pdf

DRAFT = ResumeDraft.model_validate(
    {
        "name": "Priya Sharma",
        "contact": ["priya@example.com", "+91 98765 43210", "github.com/priyasharma"],
        "summary": {
            "id": "summary",
            "text": "Hands-on experience with Python & RAG <pipelines>.",
            "evidence_ids": ["skill_py"],
        },
        "skills": ["Python", "LangChain", "FastAPI"],
        "sections": [
            {
                "name": "Projects",
                "entries": [
                    {
                        "item_id": "proj_sb",
                        "title": "Study Buddy — RAG assistant",
                        "dates": "2025 – Present",
                        "bullets": [
                            {
                                "id": "b1",
                                "evidence_ids": ["proj_sb.b1"],
                                "text": (
                                    "Built a retrieval-augmented generation pipeline over "
                                    "200+ PDFs with LangChain, cutting answer lookup time "
                                    "by 60% for 150 students"
                                ),
                            },
                            {
                                "id": "b2",
                                "evidence_ids": ["proj_sb.b2"],
                                "text": "Served answers through a FastAPI endpoint",
                            },
                        ],
                    }
                ],
            },
            {
                "name": "Education",
                "entries": [
                    {
                        "item_id": "edu",
                        "title": "B.Tech Computer Science",
                        "dates": "Aug 2022 – May 2026",
                        "bullets": [],
                    }
                ],
            },
        ],
    }
)


def test_pdf_is_real_text_and_fully_parseable():
    pdf = render_pdf(DRAFT)
    assert pdf.startswith(b"%PDF")
    text = extract_pdf_text(pdf)
    assert "Priya Sharma" in text and "priya@example.com" in text
    assert "<pipelines>" in text  # escaped correctly, not swallowed as markup

    result = check(DRAFT, pdf)
    assert result.score == 1.0, result.details
    assert result.details["bullets_recovered"] == "3/3"
    assert result.details["headings_in_order"] == "4/4"


def test_parseability_detects_lost_content():
    other = DRAFT.model_copy(deep=True)
    other.sections[0].entries[0].bullets[1].text = "A bullet that was never rendered"
    result = check(other, render_pdf(DRAFT))
    assert result.score < 1.0
    assert result.details["lost_bullets"] == ["b2"]


def test_docx_uses_heading_and_list_styles():
    doc = Document(BytesIO(render_docx(DRAFT)))
    styled = [(p.style.name, p.text) for p in doc.paragraphs]
    assert ("Heading 1", "Projects") in styled
    bullets = [t for s, t in styled if s == "List Bullet"]
    assert len(bullets) == 2 and bullets[1] == "Served answers through a FastAPI endpoint"
    assert any(t.startswith("Study Buddy") and "2025 – Present" in t for _, t in styled)
