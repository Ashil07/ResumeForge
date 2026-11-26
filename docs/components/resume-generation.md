# Resume Planner, Writer & Critic (Feature D)

## Resume Planner (node 6, LLM)

**Job:** decide *what* goes in before anyone writes *how*.

- Picks sections and their order by relevance (e.g. for an intern: Education →
  Skills → Projects → Experience; for experienced roles Experience goes first).
- Selects which projects/experiences to include (by summed evidence score across
  requirements), and drops weak ones.
- Assigns a **bullet budget** per item and an overall length target
  (default one page ≈ 450–600 words).
- Applies user instructions ("one page", "focus on ML projects").
- Output: `ResumePlan` — ordered sections, included item IDs, budgets, and which
  requirements each item should demonstrate.

## Resume Writer (node 7, LLM)

**Job:** write tailored content *only* from evidence in the plan.

Rules baked into the prompt and enforced downstream:
1. Each bullet = **action verb + task + measurable result** where the evidence
   has a number. Never invent a number.
2. Use the JD's terminology when the evidence supports it (evidence says
   "containers" and the user confirmed Docker → say "Docker").
3. Every bullet returns `evidence_ids: [...]` — at least one, all must exist.
4. Write a 2–3 line professional summary drawn from matched requirements.
5. Skills section lists only skills present in the profile, ordered by JD relevance.
6. On revision rounds, receives `critique`, `validation` and `ats.fixes` and
   must address them, changing only what's needed.

Example bullet output:

```json
{
  "text": "Built a RAG chatbot over 200+ course PDFs using LangChain and ChromaDB, cutting answer lookup time by 60%",
  "evidence_ids": ["proj_sb.b1", "proj_sb.b3"],
  "requirements_covered": ["r3", "r2"]
}
```

## Critic (node 8, LLM)

**Job:** judge *quality and relevance*, not truth.

Checks: weak or repeated verbs, bullets with no measurable outcome when evidence
has one, bullets irrelevant to the JD, overlong bullets (> ~30 words), section
order, summary genericness, length vs target. Output: `Critique` with a list of
`{bullet_id, issue, suggestion}` and an overall quality score (feeds the
"Bullet Quality" check alongside code-based checks).

## Key decisions
- **Planner before writer** avoids the classic failure of an LLM cramming
  everything in or forgetting the strongest project.
- **Critic doesn't see truth questions** — that's the Fact Validator's job.
- Prompts live in `backend/app/agents/prompts/` as versioned files so changes are
  reviewable and evaluable.

## How to test
- Snapshot tests on fixed (profile, JD) fixtures with a mocked LLM for shape.
- Offline eval set: run real models, have the Fact Validator + human spot-check
  score them; track the numbers over prompt versions.
