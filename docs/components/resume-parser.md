# Resume Parser (profile import)

## What it does
Turns an uploaded PDF or DOCX resume into a draft `CareerProfile` so users don't
have to type everything in by hand. Also reused for JD PDFs (text extraction only).

## Inputs / Outputs
- **In:** `resume.pdf` or `resume.docx` (size limit e.g. 5 MB).
- **Out:** `ProfileDraft` JSON — same shape as `CareerProfile` but every field is
  marked unconfirmed. Shown to the user for review before saving.

## How it works
1. **Extract text.**
   - PDF → **PyMuPDF** (`fitz`): `page.get_text("blocks")` keeps reading order and
     lets us detect columns.
   - DOCX → **python-docx**: iterate paragraphs *and* tables (many resumes hide
     content in tables).
2. **Clean.** Fix hyphenation, bullets (`•`, `▪`, `-`), ligatures, repeated headers/footers.
3. **Segment.** Detect section headings with a heading dictionary
   (`experience|work history|employment`, `projects`, `education`, `skills`,
   `certifications`, `achievements`…) plus font-size/bold cues from PyMuPDF.
4. **Structure.** Send each section to an LLM with structured output →
   `ProfileDraft`. Deterministic regex for email, phone, URLs, dates.
5. **Return for review.** The UI shows parsed fields side-by-side with the source text.

## Key decisions
- **LLM for structuring, code for extraction.** Text extraction must be exact;
  interpreting messy layouts is where an LLM helps.
- **Never auto-save.** A parsing mistake saved silently would poison every future resume.

## Edge cases
- Scanned image PDFs (no text layer) → detect empty text and tell the user (OCR is future scope).
- Two-column layouts → use block coordinates to order columns left-then-right.
- Non-standard headings ("What I've built") → LLM fallback classification.

## How to test
Keep 10–20 real-world sample resumes in `backend/tests/fixtures/resumes/` with
hand-written expected JSON; measure field-level precision/recall.
