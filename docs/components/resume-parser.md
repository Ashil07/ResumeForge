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
4. **Structure.** Rules turn each section into `ProfileDraft` items:
   - regexes for email, phone, URLs and date ranges;
   - "Label: a, b, c" splitting for skills;
   - for projects and experience, a non-bullet line starts a new entry and
     the bullets below it become that entry's bullets;
   - wrapped lines that start in lowercase are joined back onto the bullet
     above them;
   - entries are tagged with the user's own listed skills when they mention them.

   *Implemented in Phase 1 without an LLM* (`backend/app/parsing/`), so it is
   free, fast and unit-tested. An optional LLM pass for unusual layouts can be
   added later behind the same `ProfileDraft` contract.
5. **Return for review.** The UI shows parsed fields side-by-side with the source text.

## Key decisions
- **LLM for structuring, code for extraction.** Text extraction must be exact;
  interpreting messy layouts is where an LLM helps.
- **Never auto-save.** A parsing mistake saved silently would poison every future resume.

## Edge cases
- Scanned image PDFs (no text layer) → detect empty text and tell the user (OCR is future scope).
- Two-column layouts → use block coordinates to order columns left-then-right.
- Non-standard headings ("What I've built") → LLM fallback classification.

## Code map
| Step | Module |
|---|---|
| PDF/DOCX → text | `app/parsing/extract.py` |
| Normalise lines and bullets | `app/parsing/clean.py` |
| Heading dictionary → sections | `app/parsing/sections.py` |
| Date ranges | `app/parsing/dates.py` |
| Sections → draft items | `app/parsing/structure.py` |
| Orchestration | `app/parsing/resume_parser.py` |
| API | `POST /api/v1/profile/import`, then `POST /api/v1/profile/import/confirm` |

## How to test
`backend/tests/unit/test_resume_parser.py` builds real PDF and DOCX files from
`tests/fixtures/sample_resume.txt` and checks the structured result. Next, keep 10–20 real-world sample resumes in `backend/tests/fixtures/resumes/` with
hand-written expected JSON; measure field-level precision/recall.
