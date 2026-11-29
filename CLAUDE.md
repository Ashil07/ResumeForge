# CLAUDE.md — ResumeForge

Guidance for Claude Code (and humans) working in this repository.

## What this project is

ResumeForge is an **evidence-grounded, agentic AI career platform**. It keeps a
Master Career Profile per user and, for each job description, runs a LangGraph
pipeline that analyses the JD, retrieves matching evidence from the profile
(RAG), plans, writes, critiques and **fact-validates** a tailored resume, scores
its ATS compatibility, and hands it to the user for review and PDF/DOCX export.

**Current status: Phases 1–4 are implemented (the MVP is complete). What's left:
AI bullet-improve/regenerate, weight tuning, and deployment.**
Working today:
- auth and the career profile, with resume import;
- embeddings in pgvector;
- JD analysis and the gap report;
- the LangGraph tailoring workflow (`app/agents/`), with gap-question and
  review interrupts, the fact validator and the ATS estimate, streamed to
  Resume Studio over SSE;
- versions with edits, diffs, PDF/DOCX export and the parseability check;
- Application History and account deletion.

`docs/08-roadmap.md` tracks what's done; the code follows `docs/02-architecture.md`.

## The non-negotiable rule

> **Never generate, suggest or store a resume claim that isn't backed by the
> user's Master Career Profile.**

When writing code, enforce it structurally:
- Every `Bullet` must carry a non-empty `evidence_ids` list that points at real
  `ProfileItem`s of the same user (`docs/04-data-model.md`).
- Agents/nodes **never write to the master profile**. Only user actions, and
  gap answers the user has confirmed, may change it.
- The Fact Validator (`docs/components/fact-validator.md`) must run before any
  draft is shown as final. Unsupported bullets can't be exported.
- Never "improve" a number, title, date or tool name that isn't in the evidence.

When in doubt, ask: *could this let an unsupported claim reach the exported resume?*

## Navigating the docs (read the graph first)

A graphify knowledge graph of `docs/` lives in `graphify-out/`. **To save
tokens, check the graph before reading whole docs:**

1. Read `graphify-out/GRAPH_REPORT.md` for the god nodes, communities and how
   the concepts connect.
2. For a specific question, run `graphify query "<question>"`,
   `graphify explain "<concept>"` or `graphify path "<A>" "<B>"`.
3. Open only the doc files the graph points you to.

After changing docs, refresh the graph with `/graphify docs --update`.

| Need | File |
|---|---|
| Problem, goals, user journey | `docs/01-overview.md` |
| System layers, flows, repo layout | `docs/02-architecture.md` |
| LangGraph nodes, state, routing, interrupts | `docs/03-agent-workflow.md` |
| DB schema + Pydantic agent contracts | `docs/04-data-model.md` |
| ATS score formulas | `docs/05-ats-scoring.md` |
| Stack, packages, env vars | `docs/06-tech-stack.md` |
| REST/SSE endpoints | `docs/07-api.md` |
| Phase checklists | `docs/08-roadmap.md` |
| Terminology | `docs/09-glossary.md` |
| One component in depth | `docs/components/*.md` |
| Why something is the way it is | `docs/decisions/*.md` (ADRs) |
| Source requirements | `docs/proposal/project-brief.md` (v2, authoritative), `docs/proposal/ResumeForge_Project_Proposal_v1.pdf` (history) |

## Planned stack

- **Backend:** Python 3.11+, FastAPI, Pydantic v2, LangGraph + LangChain
- **LLMs:** Gemini / Mistral / OpenRouter, chosen per task through one `get_llm(task)` factory
- **DB:** PostgreSQL + pgvector (ADR 0003): SQLAlchemy 2 async + asyncpg, with Alembic migrations
- **RAG:** Sentence-Transformers embeddings stored in `profile_items.embedding` (pgvector, 384-dim)
- **Docs I/O:** PyMuPDF and python-docx for parsing; python-docx and ReportLab for output
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind

## Commands

```bash
# database (Docker Desktop must be running). Postgres+pgvector on localhost:5433
docker compose up -d db

# backend: run from backend/, uses uv
uv sync
cp .env.example .env                     # then set JWT_SECRET
uv run alembic upgrade head              # create/upgrade the schema
uv run python -m app.rag.backfill        # embed any items saved while embeddings were down
uv run python -m app.serve --reload     # API on :8000, docs at /docs (not plain uvicorn: see app/serve.py)
uv run pytest tests/unit                 # fast, no database needed
uv run pytest                            # + integration tests (need the db; else skipped)
uv run ruff check . && uv run ruff format .
# deploy: see docs/DEPLOY.md (backend/Dockerfile + backend/railway.json; Vercel root = frontend)

# frontend: run from frontend/
npm install
npm run dev                              # http://localhost:3000
npm run lint
```

Backend code map: `app/api/routes` (HTTP) → `app/services` (use cases) →
`app/repositories` (SQL). The other packages:

| Package | Contents |
|---|---|
| `app/models` | Pydantic contracts |
| `app/db/tables.py` | ORM |
| `migrations/` | Alembic |
| `app/parsing` | Resume import: extract → clean → sections → dates/structure |
| `app/rag` | Embeddings, chunking, indexer, retriever, gaps |
| `app/jd` | Taxonomy `skills.json`, rule and LLM analyzers, requirement extractor |
| `app/llm/factory.py` | `get_llm(task)` |
| `app/agents/prompts` | Versioned prompts |
| `app/agents/graph.py` | The LangGraph, plus `nodes/*.py` (one file per node group) |
| `app/services/runs.py` | Starts, resumes and streams runs |
| `app/render` | PDF, DOCX and the parseability check |
| `app/services/versions.py` | Versions, edits, diffs and export |

LLM keys are optional (`backend/.env`: `GEMINI_API_KEY`, `MISTRAL_API_KEY` or
`OPENROUTER_API_KEY`). Tests force `EMBEDDING_BACKEND=hash` and
`LLM_PROVIDER=none`, `CHECKPOINTER=memory` and `RATE_LIMIT_ENABLED=false`, so they never download models or call APIs.
Graph changes must keep `tests/unit/test_agent_graph.py` green: it is the end-to-end truthfulness test.

## Coding conventions

**Architecture boundaries** (from `docs/02-architecture.md`)
- Routes handle HTTP only. They call services and never hold prompts or agent logic.
- Services hold use-case logic. Repositories own all DB/vector access.
- Every LangGraph node lives in its own file under `backend/app/agents/nodes/`,
  reads the typed `TailoringState`, and returns only the keys it changes.
- Prompts live in `backend/app/agents/prompts/` as versioned files, never inline strings.

**LLM usage**
- Every LLM-backed node returns a Pydantic model via structured output. No
  free text passes between nodes.
- Use code instead of an LLM wherever possible: retrieval, gap thresholds, ATS
  scoring and rendering are deterministic (ADR 0005).
- Keep the revision loop bounded (`MAX_REVISION_ROUNDS`, default 3).

**Data contracts**
- The models in `docs/04-data-model.md` are the source of truth. If you change
  one, update the doc in the same commit.
- IDs are stable strings (`proj_sb.b1`), never list indices.
- Scope every query by `user_id`.

**Rate limits**
- Any new endpoint that is expensive (LLM, embeddings, file parsing, rendering)
  gets `dependencies=[rate_limited("<name>")]` with a `LIMITS` entry in
  `app/core/ratelimit.py`. Auth endpoints call `ratelimit.check` directly.

**Privacy and logging**
- Secrets come only from `.env` (commit `.env.example`, never `.env`).
- Log **IDs**, never content: no resume, JD, prompt or LLM text, emails, names or
  request bodies. Redaction in `app/core/logging.py` is a safety net, not permission.
- Wrap third-party/LLM failures with `log_failure(log, "what", exc)`, which logs
  the type only at WARNING and the traceback at DEBUG. Don't use `log.exception`
  around LLM calls.

**Frontend design**
- Follow `DESIGN.md`: tokens in `frontend/src/app/globals.css`, Newsreader + Schibsted
  Grotesk, light/dark via CSS variables (never hard-code colours).
- Routes: `/` is the marketing page; the app lives in the `(app)` route group
  (`/dashboard`, `/profile`, `/jobs`, `/studio/[id]`, `/history`).
- No template tells: no ALL-CAPS eyebrows, `A · B · C` joins, `→` in buttons or
  identical card grids. Check new pages at 375px wide and in both themes.

**Product wording**
- Always call the score an *estimated* ATS compatibility score. Never pass/fail.

**Testing**
- Unit-test the deterministic parts (retrieval scoring, gap thresholds, every
  ATS check, the fact-validator code layer).
- Mock LLMs in unit tests. Keep real-model evals in a separate eval suite.
- Fixtures go in `backend/tests/fixtures/` (sample resumes and JDs).

## Working agreements

- **Commits:** small, focused, Conventional Commit prefixes (`feat:`, `fix:`,
  `docs:`, `chore:`, `test:`, `refactor:`). **Don't add AI co-author or
  "Generated with" trailers.** Commits are authored by the repo owners only.
- When a design decision changes, add a new ADR in `docs/decisions/` instead of
  silently editing old ones.
- Tick roadmap checkboxes in `docs/08-roadmap.md` as features land.
- Keep docs and code in sync. A PR that changes behaviour updates the relevant doc.
