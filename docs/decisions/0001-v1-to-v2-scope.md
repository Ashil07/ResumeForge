# 0001 — Scope change from proposal v1 to brief v2

**Status:** Accepted

## Context
The original proposal (v1, 18-10-2026) described a chatbot that takes an
*uploaded resume* plus a JD and rewrites the resume. The later brief (v2)
repositions ResumeForge as an **AI Career Intelligence Platform** built around
a persistent Master Career Profile.

## Decision
v2 is the source of truth. v1 ideas that v2 doesn't contradict are kept.

| Topic | v1 proposal | v2 brief (adopted) |
|---|---|---|
| Source of truth | The uploaded resume | Master Career Profile (resume upload becomes an *import* into it) |
| Agents | Parser, JD Analyzer, Gap Analysis, Chat, Writer, ATS Checker | JD Analyzer, Requirement Extractor, Evidence Retriever, Planner, Writer, Critic, **Fact Validator**, Human Review |
| Kept from v1 | — | Gap questions, the self-improving ATS loop, the 6-check scoring weights, the parseability read-back test, anti-keyword-stuffing |
| LLMs | Mistral / Groq | Gemini, Mistral, OpenRouter |
| Vector DB | ChromaDB | FAISS / ChromaDB (pgvector alternative) → ChromaDB chosen as the default |
| Database | MongoDB | MongoDB or PostgreSQL / Supabase → [ADR 0003](0003-database.md) |
| PDF output | Typst or LaTeX | ReportLab → [ADR 0002](0002-pdf-generation.md) |
| Phases | 7 phases (~10 weeks) | 4 phases (Foundation, Intelligence, Agentic, Productisation) |
| New in v2 | — | Pages (Dashboard, Job Analysis, Resume Studio, ATS Analysis, History), version management, accept/reject and diffing, "estimated" score framing |

## Consequences
- The agent graph in [03-agent-workflow.md](../03-agent-workflow.md) merges both rosters.
- Profile ingestion is its own flow, separate from tailoring.
- The v1 PDF stays in `docs/proposal/` for history.
