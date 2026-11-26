# 03 — Agent Workflow (LangGraph)

This is the heart of ResumeForge. It combines the node roster from the v2 brief
(JD Analyzer, Requirement Extractor, Evidence Retriever, Resume Planner, Resume
Writer, Critic, Fact Validator, Human Review) with the gap-question step and the
self-improving ATS loop from the v1 proposal.

## The graph

```mermaid
flowchart TD
    START([start]) --> JDA[jd_analyzer]
    JDA --> REQ[requirement_extractor]
    REQ --> RET[evidence_retriever]
    RET --> GAP[gap_analyzer]
    GAP -->|missing items & not yet asked| ASK[[ask_user_gaps\ninterrupt]]
    ASK -->|confirmed facts added to profile| RET
    GAP -->|no open gaps| PLAN[resume_planner]
    PLAN --> WRITE[resume_writer]
    WRITE --> CRIT[critic]
    CRIT --> FACT[fact_validator]
    FACT --> ATS[ats_scorer]
    ATS --> ROUTE{route_after_scoring}
    ROUTE -->|unsupported claims\nOR score < target\nAND round < max| WRITE
    ROUTE -->|ok OR max rounds hit| HR[[human_review\ninterrupt]]
    HR -->|user requests changes| WRITE
    HR -->|approved| REND[renderer]
    REND --> PARSE[parseability_check]
    PARSE --> END([end: version saved])
```

Double-bordered nodes (`[[ ]]`) **pause** the graph with a LangGraph
`interrupt()` and wait for the user.

## Shared state

Every node reads from and writes to one typed state object. Each node only
returns the keys it changes.

```python
class TailoringState(TypedDict):
    # inputs
    user_id: str
    application_id: str
    jd_text: str
    profile: CareerProfile                 # snapshot at run start (read-only)
    user_instructions: list[str]           # "one page", "focus on ML"

    # analysis
    jd_analysis: JDAnalysis | None
    requirements: list[Requirement]
    evidence: dict[str, list[EvidenceHit]] # requirement_id -> ranked hits
    gaps: GapReport | None
    gap_answers: list[GapAnswer]           # from the user
    gaps_asked: bool

    # generation
    plan: ResumePlan | None
    draft: ResumeDraft | None
    critique: Critique | None
    validation: ValidationReport | None
    ats: ATSReport | None
    round: int                             # revision counter
    max_rounds: int                        # default 3
    target_score: int                      # default 80

    # output
    human_feedback: HumanFeedback | None
    rendered: RenderedFiles | None
```

All of these types are defined in [04-data-model.md](04-data-model.md).

## Nodes, one by one

| # | Node | LLM? | Reads | Writes | Job |
|---|---|---|---|---|---|
| 1 | `jd_analyzer` | ✅ | `jd_text` | `jd_analysis` | Understand the JD: title, seniority, domain, responsibilities, raw skill mentions, qualifications |
| 2 | `requirement_extractor` | ✅ (+ code) | `jd_analysis` | `requirements` | Turn the analysis into a deduplicated checklist; tag each item `required`/`preferred`, category, weight; normalise synonyms |
| 3 | `evidence_retriever` | ❌ | `requirements`, profile vectors | `evidence` | For each requirement, vector search the user's knowledge base, re-rank, keep top-k with scores |
| 4 | `gap_analyzer` | ⚠️ optional | `requirements`, `evidence` | `gaps` | Label each requirement **Matched / Partial / Missing** using score thresholds; write a question for each Missing item |
| 5 | `ask_user_gaps` | ❌ | `gaps` | `gap_answers`, `gaps_asked` | `interrupt()` with the questions. "Yes" answers become new profile items (embedded) and retrieval re-runs |
| 6 | `resume_planner` | ✅ | `requirements`, `evidence`, instructions | `plan` | Choose sections & order, which projects/experience to include, bullet budget per item, length target |
| 7 | `resume_writer` | ✅ | `plan`, `evidence`, feedback | `draft` | Write summary + bullets (action verb + task + measurable result) using JD terminology; **attach `evidence_ids` to every bullet** |
| 8 | `critic` | ✅ | `draft`, `requirements` | `critique` | Score quality: weak verbs, missing metrics, irrelevant items, length, repetition; produce actionable notes |
| 9 | `fact_validator` | ✅ + code | `draft`, `profile` | `validation` | For each claim, compare to cited evidence: unsupported tools, inflated numbers, wrong titles/dates. Code checks first (ids exist, numbers appear in evidence), LLM judge second |
| 10 | `ats_scorer` | ❌ (embeddings only) | `draft`, `requirements` | `ats` | Compute the 6-part compatibility score ([05-ats-scoring.md](05-ats-scoring.md)) with fixes |
| 11 | `route_after_scoring` | ❌ | `validation`, `ats`, `round` | — | Conditional edge (see below) |
| 12 | `human_review` | ❌ | `draft`, `ats` | `human_feedback` | `interrupt()` — user edits, accepts/rejects, or asks for section regeneration |
| 13 | `renderer` | ❌ | approved `draft` | `rendered` | Fill ATS-safe template → DOCX (python-docx) + PDF (ReportLab) |
| 14 | `parseability_check` | ❌ | `rendered` | `ats.parseability` | Re-extract text from the PDF and confirm every section/heading survived |

### Routing logic

```python
def route_after_scoring(state: TailoringState) -> str:
    v, ats = state["validation"], state["ats"]
    if state["round"] >= state["max_rounds"]:
        return "human_review"          # stop looping; show best effort + warnings
    if v.unsupported_claims:
        return "resume_writer"         # truth problems are always fixed first
    if ats.total < state["target_score"]:
        return "resume_writer"         # improve coverage/quality
    return "human_review"
```

The writer receives `critique`, `validation` and `ats.fixes` as feedback on the
next round, and `round` is incremented. **Unsupported claims block approval**:
if the loop exits at max rounds with unsupported claims, those bullets are
removed or flagged red in the Studio — they never silently reach export.

### Why these splits?

- **Analyzer vs extractor** — understanding a messy JD and producing a clean,
  normalised checklist are different skills; splitting them makes the checklist
  testable on its own.
- **Retriever is plain code** — ranking by similarity is deterministic and
  cheap; no reason to pay an LLM for it.
- **Critic vs validator** — "is this good?" and "is this true?" are different
  questions. Mixing them lets a model trade truth for quality.
- **Scorer is plain code** — a score that changes every time you ask it isn't
  explainable.

## Human-in-the-loop mechanics

LangGraph needs a **checkpointer** (e.g. `MongoDBSaver` / `PostgresSaver`; `MemorySaver` in tests) and a `thread_id` per run.

```python
graph = builder.compile(checkpointer=checkpointer)
cfg = {"configurable": {"thread_id": application_id}}

graph.invoke(initial_state, cfg)            # runs until first interrupt
# ... user answers in the UI ...
graph.invoke(Command(resume=answers), cfg)  # continues from the checkpoint
```

Fine-grained Studio actions (improve one bullet, regenerate one section) don't
need to re-run the whole graph: they call `resume_writer` → `fact_validator` →
`ats_scorer` scoped to that section.

## Failure handling

| Failure | Handling |
|---|---|
| LLM returns invalid JSON | Structured-output retry (max 2), then fail the node with a clear error |
| Provider timeout / rate limit | Exponential backoff; fall back to secondary provider from config |
| No evidence at all for the JD | Skip writing; tell the user the profile doesn't fit and show gaps |
| Loop doesn't converge | Stop at `max_rounds`, show best draft + remaining issues |
| Parseability check fails | Re-render with the plainest template; surface warning |

## As implemented (Phase 3)

Code: `backend/app/agents/` has `graph.py`, `state.py`, `nodes/*.py`,
`prompts/*.v1.md` and `runtime.py`. The API layer is `app/services/runs.py`.

Where the implementation refines the design above:

| Topic | Design | Implementation and why |
|---|---|---|
| State | Pydantic objects | Plain JSON dicts. Nodes validate them with the models, which keeps checkpoints portable across code changes |
| Dependencies | n/a | A DB sessionmaker and `user_id` are passed in `config["configurable"]["deps"]`, never checkpointed |
| Planner | LLM | Deterministic. Entries are ranked by summed evidence score × requirement weight, so it's explainable and free |
| Writer without an LLM | n/a | **Extractive**: your own bullets verbatim, in planned order. It can't hallucinate, and the loop is skipped because it can't improve |
| Writer with an LLM | Writes everything | Writes **only bullet text and the summary**. Titles, dates, contact details and skills are copied from the profile in code |
| Critic | LLM | Rule-based (action verb, number, length, repeated openers). The same per-bullet score feeds the ATS check |
| Fact validator | Code, then LLM | As designed. Layer 1 checks IDs, **numbers** and **named tools**; a tool found only in your skills list is *partially supported*. Layer 2 (LLM judge) runs only on AI-written bullets |
| Gap answers | Node writes the profile | The **API** saves confirmed answers (`source=gap_answer`) before resuming, so agents never write the profile |
| After review | Revise → writer | Revise → **planner**, because instructions like "one page" change the plan |
| ATS parseability | Read back the PDF | Shown as "after export" until Phase 4; the other weights are renormalised |
| Streaming | `GET /events` | The POST response is the SSE stream (see `docs/07-api.md`) |

Tests: `backend/tests/unit/test_agent_graph.py` runs the whole graph in memory
with a stub retriever. It covers the gap interrupt, review, the "one page"
revision and approval, and a fake LLM writer that invents Kubernetes and a
number. The fact validator catches both and review strips them.
`tests/integration/test_runs_api.py` covers the same flow over HTTP/SSE with
Postgres.
