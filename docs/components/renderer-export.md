# Renderer & Export

## What it does
Turns the approved `ResumeDraft` into ATS-friendly **DOCX** and **PDF** files,
then proves the PDF is machine-readable.

## ATS-safe template rules
- Single column. No tables, text boxes, images, icons, or headers/footers holding content.
- Standard headings: *Summary, Education, Skills, Experience, Projects,
  Certifications, Achievements*.
- Standard fonts (Calibri / Arial / Helvetica), 10–12 pt body.
- Contact details in the body, plain text (no icons for phone/email).
- Consistent date format (`MMM YYYY – MMM YYYY`).
- Real bullet characters, real text (no text rendered as images).

## How it works
1. **DOCX** — `python-docx`: build paragraphs with named styles (`Heading 1`,
   `List Bullet`) so ATS parsers recognise structure.
2. **PDF** — `ReportLab` (platypus `SimpleDocTemplate` + `Paragraph` flowables),
   embedding a standard font so text is selectable. (The v1 proposal suggested
   Typst/LaTeX; ReportLab was chosen in v2 to stay pure-Python — see
   [../decisions/0002-pdf-generation.md](../decisions/0002-pdf-generation.md).)
3. **Parseability check** — re-open the generated PDF with PyMuPDF, extract text,
   and verify: every section heading is found in order, every bullet's text is
   recoverable (fuzzy match ≥ 0.95), and contact details are extractable. The
   ratio feeds the *Parseability* part of the ATS score.
4. Store files under the resume version; return signed download URLs.

## How to test
Golden-file tests: render a fixed draft, extract text, compare to expected.
Open outputs in a free ATS parser/resume-parsing library as a spot check.
