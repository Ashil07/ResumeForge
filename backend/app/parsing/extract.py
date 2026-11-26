"""Step 1 of the parser: get the raw text out of a PDF or DOCX, in reading order."""

from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.core.errors import ParseError, UnsupportedFileError

SUPPORTED = (".pdf", ".docx")


def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf" or content[:5] == b"%PDF-":
        return extract_pdf(content)
    if suffix == ".docx":
        return extract_docx(content)
    raise UnsupportedFileError(
        f"Unsupported file type '{suffix or filename}'. Upload a PDF or DOCX.",
        {"supported": list(SUPPORTED)},
    )


def extract_pdf(content: bytes) -> str:
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several unrelated types
        raise ParseError("This PDF could not be opened. Is it corrupted?") from exc
    if doc.needs_pass:
        raise ParseError("This PDF is password-protected.")

    pages: list[str] = []
    for page in doc:
        # (x0, y0, x1, y1, text, block_no, block_type); type 0 = text
        blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
        pages.append("\n".join(b[4].strip() for b in _reading_order(blocks, page.rect.width)))
    doc.close()
    return "\n".join(pages)


def _reading_order(blocks: list[tuple], page_width: float) -> list[tuple]:
    """Order text blocks top-to-bottom; for a two-column layout, left column first."""
    mid = page_width / 2
    margin = page_width * 0.02
    left = [b for b in blocks if b[2] <= mid + margin]
    right = [b for b in blocks if b[0] >= mid - margin]
    two_columns = (
        len(left) >= 2 and len(right) >= 2 and (len(left) + len(right) >= 0.8 * len(blocks))
    )
    if not two_columns:
        return sorted(blocks, key=lambda b: (round(b[1], 1), b[0]))
    # Full-width blocks (e.g. the name banner) sort with the left column by height.
    return sorted(blocks, key=lambda b: (0 if b[0] < mid - margin else 1, b[1], b[0]))


def extract_docx(content: bytes) -> str:
    try:
        doc = Document(BytesIO(content))
    except Exception as exc:
        raise ParseError("This Word file could not be opened. Is it a real .docx?") from exc

    lines: list[str] = []
    # Walk the body in document order so tables (a common resume trick) keep their place.
    for el in doc.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            lines.append(_paragraph_text(Paragraph(el, doc)))
        elif tag == "tbl":
            for row in Table(el, doc).rows:
                for cell in row.cells:
                    lines.extend(_paragraph_text(p) for p in cell.paragraphs)
    return "\n".join(lines)


def _paragraph_text(p: Paragraph) -> str:
    text = p.text.strip()
    style = (p.style.name if p.style is not None else "") or ""
    is_list = "List" in style or p._p.pPr is not None and p._p.pPr.numPr is not None
    return f"• {text}" if text and is_list else text
