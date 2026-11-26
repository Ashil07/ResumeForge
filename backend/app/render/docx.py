"""ResumeDraft -> DOCX with python-docx, using Word's built-in styles
(Heading 1, List Bullet) so ATS parsers recognise the structure."""

from io import BytesIO

from docx import Document
from docx.shared import Mm, Pt

from app.models.resume import ResumeDraft


def render_docx(draft: ResumeDraft) -> bytes:
    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Mm(16)
        s.top_margin = s.bottom_margin = Mm(14)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    name = doc.add_paragraph()
    run = name.add_run(draft.name or "Your Name")
    run.bold = True
    run.font.size = Pt(18)
    if draft.contact:
        doc.add_paragraph(" | ".join(draft.contact))

    if draft.summary:
        doc.add_heading("Summary", level=1)
        doc.add_paragraph(draft.summary.text)
    if draft.skills:
        doc.add_heading("Skills", level=1)
        doc.add_paragraph(", ".join(draft.skills))
    for section in draft.sections:
        if not section.entries:
            continue
        doc.add_heading(section.name, level=1)
        for e in section.entries:
            p = doc.add_paragraph()
            p.add_run(e.title).bold = True
            if e.dates:
                p.add_run(f" | {e.dates}")
            for b in e.bullets:
                doc.add_paragraph(b.text, style="List Bullet")

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
