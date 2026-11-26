# 02 — Architecture

## The big picture

```mermaid
flowchart TB
    subgraph Client["Frontend — Next.js (React)"]
        UI1[Dashboard]
        UI2[My Career Profile]
        UI3[Job Analysis]
        UI4[Resume Studio]
        UI5[ATS Analysis]
        UI6[Application History]
    end

    subgraph API["Backend — FastAPI"]
        R1[Auth & profile routes]
        R2[Job routes]
        R3[Generation routes + SSE stream]
        R4[Export routes]
        SVC[Services layer]
    end

    subgraph AI["AI layer"]
        ORCH[LangGraph orchestrator]
        AGENTS[Agent nodes]
        LLM[(LLM provider\nGemini / Mistral / OpenRouter)]
        EMB[Embedding model\nSentence-Transformers]
    end

    subgraph Data["Data layer"]
        DB[(Primary DB\nMongoDB or Postgres)]
        VDB[(Vector DB\nChromaDB)]
        CKPT[(LangGraph checkpoints)]
        FILES[(File storage\nuploads + exports)]
    end

    Client <-->|REST + SSE| API
    SVC --> ORCH --> AGENTS
    AGENTS --> LLM
    AGENTS --> EMB
    AGENTS --> VDB
    SVC --> DB
    ORCH --> CKPT
    R4 --> FILES
```

## Layers and responsibilities

| Layer | Responsibility | Must NOT |
|---|---|---|
| **Frontend** | Forms, chat, live preview, diff view, score dashboard | Contain business logic or call LLMs directly |
| **API routes** | HTTP validation (Pydantic), auth, call services | Contain prompts or agent logic |
| **Services** | Use-case logic: create profile, start/resume a generation run, export | Know about HTTP |
| **Orchestrator** | Define the LangGraph graph, routing, loop limits, interrupts | Contain prompt text (that lives in each node) |
| **Agent nodes** | One task each; read/write graph state; structured LLM output | Write to the master profile directly |
| **Repositories** | All DB / vector DB access | Leak DB types into agents |

The rule "agents never write to the master profile" is how we keep the profile
trustworthy: only user-initiated actions (including confirming a gap answer)
change it.

## Two main flows

### Flow 1 — Profile ingestion (no agents needed beyond parsing)

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend
    participant API as FastAPI
    participant P as Resume Parser
    participant DB as Primary DB
    participant KB as Knowledge Base (Chroma)

    U->>FE: Upload resume.pdf / fill form
    FE->>API: POST /profile/import (file)
    API->>P: extract text (PyMuPDF / python-docx)
    P->>P: LLM → structured ProfileDraft (JSON)
    API-->>FE: ProfileDraft for user review
    U->>FE: Confirm / correct fields
    FE->>API: PUT /profile
    API->>DB: save profile items (each has an id)
    API->>KB: chunk + embed + upsert (id = evidence_id)
```

Parsed data is shown to the user **before** saving — parsers make mistakes, and
the profile is the source of truth.

### Flow 2 — Tailoring a resume to a job (the agent pipeline)

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend
    participant API as FastAPI
    participant G as LangGraph run
    participant KB as Knowledge Base

    U->>FE: Paste JD, click Generate
    FE->>API: POST /applications/{id}/generate
    API->>G: start run (thread_id = application id)
    G->>G: analyse JD → extract requirements
    G->>KB: retrieve evidence per requirement
    G->>G: gap analysis
    alt missing requirements
        G-->>API: interrupt(gap questions)
        API-->>FE: SSE event "needs_input"
        U->>FE: answers (yes + details / no)
        FE->>API: POST /runs/{id}/resume
        API->>G: resume with answers
    end
    G->>G: plan → write → critique → validate → score (loop)
    G-->>API: interrupt(draft for human review)
    API-->>FE: SSE event "draft_ready"
    U->>FE: edit / accept / regenerate section
    FE->>API: POST /runs/{id}/resume (approved)
    G->>G: render + parseability check
    API-->>FE: version saved, download links
```

Progress is streamed to the browser with **Server-Sent Events** so the user can
watch each agent work. Because LangGraph checkpoints state after every node, a
run can pause for minutes or days and resume exactly where it stopped.

## Planned repository layout

```
resumeforge/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory
│   │   ├── api/routes/          # profile.py, jobs.py, generation.py, export.py
│   │   ├── core/                # config (pydantic-settings), security, logging
│   │   ├── models/              # Pydantic schemas = the data contracts (doc 04)
│   │   ├── services/            # use-case logic
│   │   ├── repositories/        # DB + vector DB access
│   │   ├── parsing/             # resume & JD text extraction
│   │   ├── rag/                 # chunking, embedding, retrieval, re-ranking
│   │   ├── agents/
│   │   │   ├── graph.py         # LangGraph definition (doc 03)
│   │   │   ├── state.py         # TailoringState
│   │   │   ├── nodes/           # one file per node
│   │   │   └── prompts/         # prompt templates, versioned
│   │   ├── ats/                 # scoring checks (doc 05)
│   │   └── render/              # DOCX + PDF generation
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── fixtures/            # sample resumes + JDs
├── frontend/                    # Next.js app (app router)
│   └── src/app/(dashboard|profile|jobs|studio|ats|history)/
├── docs/                        # you are here
└── CLAUDE.md
```

## Cross-cutting concerns

**LLM provider abstraction.** All model calls go through one factory
(`get_llm(task)`) so Gemini / Mistral / OpenRouter can be swapped per task via
config. Cheap fast models for extraction; stronger models for writing.

**Structured outputs everywhere.** Every LLM-backed node returns a Pydantic
model (via `with_structured_output`). Free text between nodes is not allowed —
it's what makes the pipeline testable.

**Determinism where possible.** Retrieval, gap labelling thresholds, ATS checks
and rendering are plain code, not LLM calls. LLMs are used only where language
understanding/generation is actually needed.

**Privacy.** Resumes contain personal data. Store secrets in `.env`, never log
full resume text or PII, scope every query by `user_id`, and let users delete
their profile and all derived vectors.

**Observability and PII-safe logging.** Implemented in `backend/app/core/logging.py`
and `request_log.py`.
- **One access line per request:** method, route *template*
  (`/api/v1/versions/{version_id}`), status, duration and an `X-Request-ID`
  (also returned to the client). **Never** query strings, bodies, client IPs or
  emails.
- **Redaction:** every formatted line, tracebacks included, is redacted.
  Emails, phone numbers, bearer tokens, JWTs, API keys,
  `password=`/`token=` values and URL query strings are masked, and lines are
  capped at 4,000 characters.
- **LLM failures:** logged as the exception *type* only at WARNING. Provider
  errors can echo prompt text, i.e. resume content. The redacted traceback
  goes to DEBUG only.
- **uvicorn:** its loggers go through the same formatter. Its own access log is
  silenced, because it would print query strings and IPs.
- **Format:** `LOG_FORMAT=json` for log collectors, `text` for local development.

Rule for contributors: log **IDs**, never content. Redaction is a safety net,
not permission. A regex can't recognise a pasted paragraph about a person.
Per-node token and latency tracing (LangSmith or Langfuse) is still future work.

**Rate limiting.** `backend/app/core/ratelimit.py` is a sliding-window
limiter. Over the limit, a request gets **429** with `Retry-After`.

| Limit | Applies to | Key |
|---|---|---|
| 20 / min | login | IP |
| 10 / 15 min | login | email |
| 5 / hour | registration | IP |
| 20 / hour | generation runs (start + resume) | user |
| 30 / hour | JD analyses | user |
| 30 / hour | resume or JD file parses | user |
| 60 / hour | exports | user |

The counters live in process memory. **With more than one API instance, move
them to Redis** (same `hit(key, limit)` interface). `TRUST_PROXY_HEADERS=true`
reads the client IP from `X-Forwarded-For`. Enable it only behind a proxy you
control; otherwise anyone could spoof the header.

**Cost & latency guards.** Max revision rounds (default 3), per-run token budget,
caching of JD analysis and embeddings by content hash.
