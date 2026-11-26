# 01 — Overview

## The problem

Most companies filter resumes with an **Applicant Tracking System (ATS)** before
a human reads them. Good candidates get rejected because:

- their resume doesn't use the job's keywords,
- its layout can't be parsed by the ATS,
- the most relevant experience isn't highlighted.

Tailoring a resume by hand for every application is slow. Students and freshers
often don't know what an ATS looks for. Existing AI resume tools frequently
**invent** skills the person doesn't have — which falls apart in the interview —
and most ATS checkers show a bare number without explaining it.

## The idea

Stop treating "the resume" as the source of truth. Instead keep a **Master
Career Profile** — a structured, complete record of everything the candidate
has done — and *generate* a resume from it for each job.

```mermaid
flowchart LR
    P[Master Career Profile] --> J[Job Description Analysis]
    J --> R[Evidence Retrieval - RAG]
    R --> G[Agentic Resume Generation]
    G --> H[Human Review & Export]
    H -->|new facts confirmed by user| P
```

## The one rule that shapes everything

> **ResumeForge never invents qualifications, skills, achievements or
> experience.**

Concretely, this means:

1. Every bullet in a generated resume carries a list of **evidence IDs** pointing
   at items in the career profile it was derived from.
2. A dedicated **Fact Validator** node checks every claim against its evidence
   and rejects anything unsupported.
3. When the job asks for something the profile lacks, the system **asks the
   user** instead of guessing. Only facts the user confirms are added to the
   profile.

Almost every design decision in these docs traces back to this rule. If you're
ever unsure how to implement something, ask: *"could this let an unsupported
claim reach the final resume?"*

## Goals

| Goal | How we'll know |
|---|---|
| Tailor a resume to any JD in minutes | End-to-end generation completes in < ~2 min |
| High ATS compatibility *and* human readability | Estimated score ≥ target without tripping the keyword-stuffing penalty |
| Zero fabricated content | Fact Validator pass rate = 100% on the final draft |
| Explainable scoring | Every score comes with a breakdown and concrete fixes |
| User stays in control | Any bullet/section can be edited, regenerated, accepted or rejected |
| One profile, many resumes | Each application stores its own resume version |

## Non-goals

- Guaranteeing that a resume passes a specific company's ATS (there's no
  universal ATS — the score is an **estimate**).
- Writing content the user hasn't confirmed.
- Fancy visual templates (columns, icons, tables) — they hurt ATS parsing.

## User journey

1. **Build the profile.** Sign up, then either upload an existing resume
   (PDF/DOCX → parsed into the profile) or fill in the profile manually.
   Add projects, experience, certifications, hackathons, links.
2. **Add a job.** Paste a JD or upload a JD PDF on the *Job Analysis* page.
3. **See the fit.** The system extracts requirements and shows which are
   *Matched*, *Partially matched* or *Missing*, with the evidence for each.
4. **Fill gaps honestly.** For missing skills the assistant asks, e.g.
   *"The job asks for Docker — have you used it in any project?"* Confirmed
   answers become new profile entries.
5. **Generate.** The agent pipeline plans, writes, critiques and validates a
   tailored resume, then scores it.
6. **Refine in Resume Studio.** Edit text, ask AI to improve a bullet,
   regenerate a section, accept/reject suggestions, diff against the original.
7. **Check ATS Analysis.** Read the score breakdown and suggested fixes.
8. **Export & track.** Download PDF/DOCX. The version is saved against the
   application in *Application History*.

## Pages

| Page | Purpose |
|---|---|
| Dashboard | Applications overview, recent resumes, profile completion % |
| My Career Profile | CRUD for skills, projects, education, experience, etc. |
| Job Analysis | Upload a JD, view extracted requirements and fit |
| Resume Studio | Generate, edit, compare and customise resumes |
| ATS Analysis | Score breakdown, missing keywords, fixes |
| Application History | Every application and its resume version(s) |

## Where to go next

- How the pieces fit together → [02-architecture.md](02-architecture.md)
- How the agents actually run → [03-agent-workflow.md](03-agent-workflow.md)
- Unfamiliar term? → [09-glossary.md](09-glossary.md)
