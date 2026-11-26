# 08 — Roadmap

The v2 brief splits the work into four phases. The v1 proposal's seven phases
fit inside them (shown in brackets). Each phase ends with something you can
demo.

## Phase 0 — Research & design  [v1 phase 1]
- [x] Write the proposal (v1) and refine the brief (v2)
- [x] Design docs: architecture, agent graph, contracts, scoring (this repo)
- [ ] Collect 20 sample resumes and 20 JDs into `backend/tests/fixtures/`
- [ ] Hand-label the expected requirements for 10 JDs (the golden set)
- [x] Resolve open decisions: DB choice → Postgres + pgvector ([ADR 0003](decisions/0003-database.md))

## Phase 1 — Foundation  [v1 phase 2, part]
**Demo:** sign up, build a profile manually or by importing a resume, and see it saved.
- [x] Scaffold `backend/` (FastAPI, settings, health check, Docker Postgres)
- [x] Scaffold `frontend/` (Next.js 15 + Tailwind)
- [x] Auth API (register/login/me with JWT)
- [x] Database, Alembic migration and repositories; `users`, `career_profiles`, `profile_items`
- [x] Profile CRUD API with evidence IDs, bullet-parent rules and per-user scoping
- [x] Resume parser, rule-based (PyMuPDF / python-docx → `ProfileDraft`), plus the import/confirm API
- [ ] Optional LLM structuring pass for layouts the rules miss (needs an API key)
- [x] *My Career Profile* page with an import review screen, plus login/register
- [x] Profile completion API and Dashboard page

## Phase 2 — Intelligence  [v1 phase 2–3]
**Demo:** paste a JD and see a requirement checklist with Matched / Partial / Missing and the evidence for each.
- [x] Embedding service (fastembed, [ADR 0006](decisions/0006-fastembed-embeddings.md)) filling `profile_items.embedding`: embed on save, re-embed on edit, backfill command
- [x] `jd_analyzer` (LLM with structured output, plus a rule-based fallback) and `requirement_extractor`, with the skill taxonomy (`app/jd/skills.json`)
- [x] `evidence_retriever` (pgvector search, explicit-mention boost, recency boost)
- [ ] Optional cross-encoder re-rank
- [x] `gap_analyzer` and gap questions, plus a weighted fit score
- [x] Applications API (create from text or file, analyse, CRUD) and the LLM analysis cache
- [x] *Job Analysis* pages (list, new JD, requirement checklist with evidence)
- [x] Answering gap questions in the UI (done in Phase 3 as the `ask_user_gaps` interrupt in Resume Studio)
- [ ] Retrieval eval: precision@k / recall@k on labelled pairs (needs the fixtures from Phase 0)

## Phase 3 — Agentic workflow  [v1 phase 3–4]
**Demo:** click Generate, watch the agents run live, answer a gap question, and get a validated draft.
- [x] `TailoringState`, graph wiring, and a Postgres checkpointer (in-memory for tests)
- [x] `ask_user_gaps` interrupt, with resume via the API; confirmed answers are saved as `gap_answer` profile items
- [x] `resume_planner` (deterministic, evidence-driven), `resume_writer` (LLM, or extractive when no key, always with evidence IDs), `critic` (rule-based)
- [x] `fact_validator`: deterministic layer for IDs, numbers and tools, plus an LLM judge for AI-written bullets
- [x] `ats_scorer` (5 of 6 checks; parseability waits for Phase 4 rendering) and the revision loop with `max_rounds`
- [x] `human_review` interrupt (approve, or revise with feedback) that strips unsupported bullets
- [x] SSE event stream (POST) and the *Resume Studio* agent timeline
- [ ] Scoped "improve this bullet" / "regenerate section" endpoints
- [ ] Run against real LLMs and tune prompts (needs an API key)
- [ ] Adversarial fact-validation test set (target ≥ 95% catch rate). Started: unit cases for inflated numbers, invented tools and fake IDs

## Phase 4 — Productisation  [v1 phase 5–7]
**Demo:** the full journey from profile to downloaded PDF, with history.
- [x] *Resume Studio*: per-bullet edit and delete (each save is a new revision), validation flags, diff against the parent revision
- [ ] *Resume Studio*: AI "improve this bullet" / "regenerate section", accept/reject suggestions (need an LLM key to be useful)
- [x] ATS breakdown with fixes, shown in Resume Studio (a separate *ATS Analysis* page wasn't needed)
- [x] Renderer: DOCX (python-docx) and PDF (ReportLab), plus the PDF read-back parseability check that completes the ATS score
- [x] Version management (auto-saved on approval, immutable after export, profile-change warning) and *Application History*
- [x] Delete my account, including LangGraph checkpoints, which hold profile snapshots
- [ ] Tune the score weights against human-rated pairs
- [x] Rate limiting: login (per IP and email), registration, runs, analyses, file parses, exports
- [x] Structured, PII-safe logging (redaction, request IDs, route-template access log, JSON output)
- [ ] Redis-backed limiter for multi-instance deploys; LLM token/latency tracing
- [ ] Deploy (e.g. frontend on Vercel; backend and DB on Render / Railway / Fly + Supabase)

## MVP cut
The MVP is **Phases 1–3 plus export from Phase 4**: profile in, JD in, a
validated tailored resume with an estimated ATS score out, as a PDF/DOCX.

## Future scope
Cover letters · interview prep from the tailored resume · skill-gap learning
plans · career recommendations · GitHub/LinkedIn import · n8n job-board
automation · multiple templates and languages · OCR for scanned resumes.
