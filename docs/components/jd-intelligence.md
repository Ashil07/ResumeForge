# JD Intelligence — Analyzer + Requirement Extractor (Feature B)

## What it does
Converts a pasted or uploaded job description into a clean, weighted checklist
of requirements — the *target* everything else is measured against.

## Inputs / Outputs
- **In:** `jd_text` (pasted, or extracted from a JD PDF by the parser).
- **Out:** `JDAnalysis` (understanding) and `list[Requirement]` (checklist).

## How it works

**Node 1 — `jd_analyzer` (LLM, structured output).** Extracts:
job title, company, seniority/experience level, domain, responsibilities,
required technical skills, preferred skills, educational qualifications,
experience requirements, tools/technologies, important ATS keywords.

**Node 2 — `requirement_extractor` (LLM + code).**
1. Flatten the analysis into atomic requirements: one skill/qualification each.
2. **Normalise** with a synonym map (`"JS"`, `"Javascript"` → `javascript`;
   `"ML"` → `machine learning`; `"Postgres"` → `postgresql`).
3. **Deduplicate** (same canonical name).
4. **Tag** each: `priority` = required | preferred, `category` = technical_skill |
   tool | qualification | experience | soft_skill | responsibility.
5. **Weight**: required = 1.0, preferred = 0.5; ×1.2 if mentioned 3+ times in the JD.

## Example

JD snippet: *"AI Engineer Intern. Strong Python. Experience with LangChain or
LangGraph and RAG. Familiarity with Docker is a plus. Pursuing B.Tech in CS."*

```json
[
  {"id": "r1", "name": "python",        "priority": "required",  "category": "technical_skill", "weight": 1.0},
  {"id": "r2", "name": "langgraph",     "priority": "required",  "category": "tool", "aliases": ["langchain"], "weight": 1.0},
  {"id": "r3", "name": "rag",           "priority": "required",  "category": "technical_skill", "weight": 1.0},
  {"id": "r4", "name": "docker",        "priority": "preferred", "category": "tool", "weight": 0.5},
  {"id": "r5", "name": "b.tech computer science (pursuing)", "priority": "required", "category": "qualification", "weight": 1.0}
]
```

## Key decisions
- Two nodes, not one: the checklist must be deterministic and testable even if
  the analysis prompt changes.
- Synonym map is a versioned data file (`skills_synonyms.yaml`), not prompt text.
- Cache by `sha256(jd_text)` — re-analysing the same JD wastes tokens.

## Edge cases
- Very long JDs with company boilerplate → strip "About us"/benefits sections first.
- "X or Y" requirements → one requirement with `aliases`.
- JD with no explicit skills (e.g. generic internship) → fall back to responsibilities.

## How to test
Golden set of ~20 JDs with expected requirement lists; assert recall on
required skills ≥ 90%, and that normalisation is stable.
