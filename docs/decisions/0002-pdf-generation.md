# 0002 — Use ReportLab for PDF output

**Status:** Accepted

## Context
v1 proposed Typst or LaTeX for PDFs. Both produce beautiful output but need an
external binary in the deployment image, and their templates are a separate
language. v2 lists ReportLab.

## Decision
Generate PDFs with **ReportLab** (platypus flowables) and DOCX files with
**python-docx**. Both are driven by the same `ResumeDraft`.

## Consequences
- Pure Python: no system dependencies, easy to deploy and test.
- Layout code is more verbose than a Typst template. That's acceptable, because
  the ATS-safe layout is deliberately simple (single column, standard fonts).
- The parseability check (PyMuPDF read-back) validates the output in CI.
- If richer templates are wanted later, Typst can be added as a second renderer
  behind the same interface.
