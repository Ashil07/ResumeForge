# 08 — Roadmap

The v2 brief splits the work into four phases. The v1 proposal's seven phases
fit inside them (shown in brackets). Each phase ends with something you can
demo.

## Phase 0 — Research & design  [v1 phase 1]
- [x] Write the proposal (v1) and refine the brief (v2)
- [x] Design docs: architecture, agent graph, contracts, scoring (this repo)
- [ ] Collect 20 sample resumes and 20 JDs into `backend/tests/fixtures/`
- [ ] Hand-label the expected requirements for 10 JDs (the golden set)
- [ ] Resolve open decisions: DB choice ([ADR 0003](decisions/0003-database.md))

## Phase 1 — Foundation  [v1 phase 2, part]
**Demo:** sign up, build a profile manually or by importing a resume, and see it saved.
- [ ] Scaffold `backend/` (FastAPI, settings, logging, health check) and `frontend/` (Next.js)
- [ ] Auth (register/login/JWT)
- [ ] Database and repositories; `career_profiles`, `profile_items`
- [ ] Profile CRUD API and *My Career Profile* page
- [ ] Resume parser (PyMuPDF / python-docx → LLM → `ProfileDraft`) with a review screen
- [ ] Dashboard showing profile completion

## Phase 2 — Intelligence  [v1 phase 2–3]
**Demo:** paste a JD and see a requirement checklist with Matched / Partial / Missing and the evidence for each.
- [ ] Embedding service and ChromaDB knowledge base (embed on save, delete on remove)
- [ ] `jd_analyzer` and `requirement_extractor`, plus the synonym map
- [ ] `evidence_retriever` (vector search, keyword boost, optional re-rank)
- [ ] `gap_analyzer` and gap questions
- [ ] *Job Analysis* page
- [ ] Retrieval eval: precision@k / recall@k on labelled pairs

## Phase 3 — Agentic workflow  [v1 phase 3–4]
**Demo:** click Generate, watch the agents run live, answer a gap question, and get a validated draft.
- [ ] `TailoringState`, graph wiring and checkpointer
- [ ] `ask_user_gaps` interrupt, with resume via the API
- [ ] `resume_planner`, `resume_writer` (with evidence IDs), `critic`
- [ ] `fact_validator` (deterministic layer + LLM judge)
- [ ] `ats_scorer` and the revision loop with `max_rounds`
- [ ] SSE event stream and an agent timeline in the UI
- [ ] Adversarial fact-validation test set (target ≥ 95% catch rate)

## Phase 4 — Productisation  [v1 phase 5–7]
**Demo:** the full journey from profile to downloaded PDF, with history.
- [ ] *Resume Studio*: block editor, improve bullet, regenerate section, accept/reject, diff
- [ ] *ATS Analysis* page with breakdown and fixes
- [ ] Renderer: DOCX (python-docx) and PDF (ReportLab), plus the parseability check
- [ ] Version management and *Application History*
- [ ] Tune the score weights against human-rated pairs
- [ ] Hardening: rate limits, PII-safe logging, delete-my-data
- [ ] Deploy (e.g. frontend on Vercel; backend and DB on Render / Railway / Fly)

## MVP cut
The MVP is **Phases 1–3 plus export from Phase 4**: profile in, JD in, a
validated tailored resume with an estimated ATS score out, as a PDF/DOCX.

## Future scope
Cover letters · interview prep from the tailored resume · skill-gap learning
plans · career recommendations · GitHub/LinkedIn import · n8n job-board
automation · multiple templates and languages · OCR for scanned resumes.
