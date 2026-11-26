# ResumeForge — Project Brief (v2)

> This is the **current** description of the project. It refines the original
> proposal (`ResumeForge_Project_Proposal_v1.pdf`, dated 18-10-2026). Where the
> two disagree, this brief wins. The differences are tracked in
> [`../decisions/0001-v1-to-v2-scope.md`](../decisions/0001-v1-to-v2-scope.md).

## Positioning

ResumeForge is an **AI Career Intelligence Platform**: it keeps a complete,
structured profile of a candidate and, for each job or internship, produces an
**evidence-backed, tailored resume**. It is *not* "just another AI resume
maker" — the differentiator is the **evidence-grounded agentic architecture**.

Disciplines: **AI + RAG + Agentic AI**.

## Core principle

> **ResumeForge must never invent qualifications, skills, achievements or
> experience.** Every claim in a generated resume must be grounded in the
> user's actual profile.

## Core workflow

```
Master Career Profile  →  Job Description Analysis  →  Evidence Retrieval (RAG)
        →  Agentic Resume Generation  →  Human Review & Export
```

1. **Master Career Profile** — skills, projects, experience, certifications, achievements.
2. **Job Description Analysis** — extract skills, qualifications, keywords, requirements.
3. **Evidence Retrieval (RAG)** — find the relevant projects/skills/experience in the profile.
4. **Agentic Resume Generation** — plan, write, validate and optimise.
5. **Human Review & Export** — edit, refine, preview, download PDF/DOCX.

## Main features

| ID | Feature | Summary |
|----|---------|---------|
| A | Master Career Profile | Central, editable database of everything about the candidate (personal info, education, skills, projects, experience, certifications, achievements, hackathons, GitHub/portfolio links). |
| B | Job Description Intelligence | Paste or upload a JD; extract required/preferred skills, qualifications, experience, responsibilities, ATS keywords into a structured object. |
| C | RAG Evidence Retrieval | Search the profile for evidence matching each requirement and rank it by relevance. |
| D | Agentic Resume Generation | LangGraph pipeline of specialised nodes (see below) instead of one LLM call. |
| E | Human-in-the-loop editing | Manual edits, improve one bullet, regenerate a section, accept/reject suggestions, diff original vs modified. |
| F | ATS Analysis | Keyword / skill / qualification coverage, missing skills, structure, relevance — shown as an **estimated** compatibility score, never a guarantee. |
| G | Resume Version Management | One resume version per application; the master profile is never modified by tailoring. |

### Agent / node roster (Feature D)

| Agent/node | Responsibility |
|---|---|
| JD Analyzer | Understands job requirements |
| Requirement Extractor | Creates a structured skill checklist |
| Evidence Retriever | Retrieves relevant candidate information |
| Resume Planner | Decides what to include and prioritise |
| Resume Writer | Generates tailored content |
| Critic Agent | Checks quality and relevance |
| Fact Validator | Detects unsupported claims |
| Human Review | Lets the user approve and edit |

## Proposed technology stack

| Layer | Choice |
|---|---|
| Frontend | React / Next.js |
| Backend | Python + FastAPI |
| Agent orchestration | LangGraph (core), LangChain |
| LLM providers | Gemini, Mistral, OpenRouter |
| Vector database | FAISS / ChromaDB (pgvector as alternative) |
| Database | MongoDB or PostgreSQL / Supabase |
| Automation & export | n8n, python-docx, ReportLab |

## Application pages

| Page | Purpose |
|---|---|
| Dashboard | Overview of applications, recent resumes, profile completion |
| My Career Profile | Manage skills, projects, education, experience |
| Job Analysis | Upload a JD and analyse compatibility |
| Resume Studio | Generate, edit and customise resumes |
| ATS Analysis | Keyword matching and improvement suggestions |
| Application History | Track applications and their resume versions |

## What makes it different

| Traditional AI resume builder | ResumeForge |
|---|---|
| Upload existing resume | Maintain a complete career profile |
| Rewrite existing content | Retrieve relevant evidence |
| Single AI generation | Multi-stage agent workflow |
| Generic keyword matching | Semantic and evidence-based matching |
| Possible hallucinations | Claim validation |
| One final document | Multiple job-specific versions |
| Limited control | Human-in-the-loop refinement |

## Roadmap (4 phases)

1. **Foundation** — authentication, career profile, project & experience management, database.
2. **Intelligence** — JD parsing, embeddings, vector search, RAG retrieval and matching.
3. **Agentic workflow** — LangGraph orchestration, resume generation, critic and fact validation.
4. **Productisation** — resume editor, ATS analysis, PDF/DOCX export, version management, application tracking.

## Engineering concepts demonstrated

RAG · agentic / multi-agent orchestration · semantic search & vector databases ·
structured LLM outputs · human-in-the-loop systems · prompt engineering &
evaluation · backend API development · document parsing & generation ·
hallucination detection.

## Future expansion

Interview preparation, skill-gap analysis, career recommendations, cover
letters, job-board integration via n8n, GitHub/LinkedIn import.
