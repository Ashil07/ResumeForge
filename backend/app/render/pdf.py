"""ResumeDraft -> ATS-safe PDF with ReportLab (ADR 0002).

Template rules (docs/components/renderer-export.md): single column, standard
headings, a standard font (Helvetica, so text is real and selectable), plain-text
contact line, real bullet characters, no tables, images or icons.
"""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from app.models.resume import ResumeDraft

INK = HexColor("#1c1c1a")
MUTED = HexColor("#555555")

STYLES = {
    "name": ParagraphStyle(
        "name", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=INK
    ),
    "contact": ParagraphStyle(
        "contact", fontName="Helvetica", fontSize=9.5, leading=13, textColor=MUTED, spaceAfter=4
    ),
    "heading": ParagraphStyle(
        "heading",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=INK,
        spaceBefore=8,
        spaceAfter=1,
    ),
    "entry": ParagraphStyle(
        "entry", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=INK, spaceBefore=4
    ),
    "body": ParagraphStyle(
        "body", fontName="Helvetica", fontSize=10, leading=13.5, textColor=INK, alignment=TA_LEFT
    ),
    "bullet": ParagraphStyle(
        "bullet",
        fontName="Helvetica",
        fontSize=10,
        leading=13.5,
        textColor=INK,
        leftIndent=12,
        bulletIndent=2,
        spaceBefore=1,
    ),
}


def section_headings(draft: ResumeDraft) -> list[str]:
    """Headings in the order they are rendered (used by the parseability check)."""
    out = []
    if draft.summary:
        out.append("Summary")
    if draft.skills:
        out.append("Skills")
    return out + [s.name for s in draft.sections if s.entries]


def render_pdf(draft: ResumeDraft) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"{draft.name or 'Resume'}",
        author=draft.name or "",
    )
    flow = []
    flow.append(Paragraph(escape(draft.name or "Your Name"), STYLES["name"]))
    if draft.contact:
        flow.append(Paragraph(escape(" | ".join(draft.contact)), STYLES["contact"]))

    def heading(text: str) -> None:
        flow.append(Paragraph(text.upper(), STYLES["heading"]))
        flow.append(HRFlowable(width="100%", thickness=0.6, color=MUTED, spaceAfter=3))

    if draft.summary:
        heading("Summary")
        flow.append(Paragraph(escape(draft.summary.text), STYLES["body"]))
    if draft.skills:
        heading("Skills")
        flow.append(Paragraph(escape(", ".join(draft.skills)), STYLES["body"]))
    for section in draft.sections:
        if not section.entries:
            continue
        heading(section.name)
        for e in section.entries:
            title = f"<b>{escape(e.title)}</b>"
            if e.dates:
                title += f'  <font name="Helvetica" color="#555555">| {escape(e.dates)}</font>'
            flow.append(Paragraph(title, STYLES["entry"]))
            for b in e.bullets:
                flow.append(Paragraph(escape(b.text), STYLES["bullet"], bulletText="•"))
        flow.append(Spacer(1, 2))
    doc.build(flow)
    return buf.getvalue()
