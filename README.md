# ResumeForge

**An evidence-grounded, agentic AI career platform that builds a tailored resume
for every job — without inventing anything.**

ResumeForge keeps a complete *Master Career Profile* of a candidate. When the
candidate supplies a job description, a LangGraph pipeline of specialised
agents analyses the job, retrieves matching evidence from the profile (RAG),
plans and writes a tailored resume, critiques it, validates every claim against
the profile, scores it for ATS compatibility, and hands it back to the human for
review and export (PDF / DOCX). Each application gets its own resume version;
the master profile is never altered.

> **Status:** MVP implemented (Phases 1–4): profile, JD analysis, LangGraph
> tailoring with fact validation, PDF/DOCX export and version history.
> **New here? Start with [docs/SETUP.md](docs/SETUP.md)** to run it locally with Supabase.

## Why it's different

| Traditional AI resume builder | ResumeForge |
|---|---|
| Rewrites the resume you upload | Retrieves evidence from a full career profile |
| One LLM call | Multi-stage agent workflow (LangGraph) |
| Can hallucinate skills | Fact Validator rejects unsupported claims |
| A single bare ATS number | Explainable, estimated compatibility breakdown |
| One document | A saved version per application |

## Documentation map

Start with **Overview**, then **Architecture**, then dip into whatever you're building.

| Doc | What you'll learn |
|---|---|
| [docs/SETUP.md](docs/SETUP.md) | **Run it locally**: Supabase, `.env`, migrations, tests, the full journey |
| [docs/DEPLOY.md](docs/DEPLOY.md) | **Put it online**: Railway (backend), Vercel (frontend), Supabase |
| [docs/01-overview.md](docs/01-overview.md) | The problem, the goals, the user journey, the core principle |
| [docs/02-architecture.md](docs/02-architecture.md) | System diagram, layers, request lifecycle |
| [docs/03-agent-workflow.md](docs/03-agent-workflow.md) | The LangGraph state machine, node by node |
| [docs/components/](docs/components/) | One page per component: inputs, outputs, how it works, tests |
| [docs/04-data-model.md](docs/04-data-model.md) | Database collections and the JSON contracts between agents |
| [docs/05-ats-scoring.md](docs/05-ats-scoring.md) | How the compatibility score is computed, with a worked example |
| [docs/06-tech-stack.md](docs/06-tech-stack.md) | Every technology, why it was chosen, alternatives |
| [docs/07-api.md](docs/07-api.md) | Planned REST endpoints |
| [docs/08-roadmap.md](docs/08-roadmap.md) | Build phases as checklists |
| [docs/09-glossary.md](docs/09-glossary.md) | RAG, embeddings, ATS, agents… explained simply |
| [docs/decisions/](docs/decisions/) | Architecture decision records (ADRs) |
| [docs/proposal/](docs/proposal/) | Original proposal (v1 PDF) and current project brief (v2) |

## Planned stack

Next.js · FastAPI · LangGraph / LangChain · Gemini / Mistral / OpenRouter ·
Sentence-Transformers · ChromaDB (FAISS / pgvector alternatives) ·
MongoDB or PostgreSQL · python-docx · ReportLab · n8n (later)

## Authors

Mohammad Ashil · Manvith H Suvarna
