# Knowledge Base, Evidence Retriever & Gap Analyzer (Feature C)

This is the **RAG** part of ResumeForge and the reason it doesn't hallucinate:
the writer only ever sees evidence that was retrieved from the user's own profile.

## Knowledge base

| Setting | Value (initial) |
|---|---|
| Vector DB | ChromaDB (persistent, local) — one collection, filtered by `user_id` |
| Embedding model | Sentence-Transformers `all-MiniLM-L6-v2` (384-dim, CPU-fast); upgrade to `bge-small-en-v1.5` if recall is weak |
| Chunk unit | One profile item: each bullet, each skill, each certification, each project summary |
| Chunk text | Contextualised: `"[Project: ResumeForge] Built a LangGraph pipeline…"` so a bullet keeps its parent context |
| Metadata | `user_id, evidence_id, item_type, parent_id, start_date, end_date, skills[]` |

## Evidence Retriever (node 3, no LLM)

For each requirement:

1. **Query text** = `name + aliases + category hint` (e.g. `"docker containerisation deployment"`).
2. **Vector search** top-k = 8 within `user_id`.
3. **Keyword boost** — +0.15 if the canonical skill appears in the item's
   `skills[]` metadata or text (catches exact matches embeddings may underrate).
4. **Recency boost** — small bonus for items from the last 2 years.
5. **Re-rank** (optional, phase 2+): cross-encoder `ms-marco-MiniLM-L-6-v2` on the top 8.
6. Keep hits above a minimum score; store as `EvidenceHit {evidence_id, score, snippet}`.

## Gap Analyzer (node 4)

Labels each requirement using the best hit's score:

| Label | Rule (initial thresholds, tune in testing) | Meaning |
|---|---|---|
| **Matched** | best ≥ 0.60, or exact skill-tag match | Strong evidence; highlight it |
| **Partial** | 0.40 ≤ best < 0.60 | Related evidence; writer may frame it carefully ("worked with containers" ≠ "Docker") |
| **Missing** | best < 0.40 | No evidence → ask the user |

For each **Missing** requirement it writes a specific, honest question:
*"The job asks for Docker. Have you used Docker in any project, internship or
course? If yes, briefly describe what you did."*

### Gap answers → new evidence
- **Yes + details** → becomes a new profile item (`source: "gap_answer"`), is
  embedded, and retrieval re-runs for that requirement.
- **No** → requirement stays Missing; the writer will not mention it; the ATS
  report lists it as a skill gap (useful for learning plans later).

## Example

Requirement `rag` (required). Top hits:

| evidence_id | snippet | score | label |
|---|---|---|---|
| `proj_rf.b1` | "[Project: Study Buddy] Built a RAG chatbot over course PDFs using ChromaDB" | 0.78 | Matched |
| `skill_chroma` | "ChromaDB" | 0.55 | — |

## How to test
- Hand-labelled pairs (profile item, requirement, should-match?) → measure precision@k / recall@k.
- Regression test: changing the embedding model must not drop recall below baseline.
- Gap labelling thresholds have unit tests at the boundaries.
