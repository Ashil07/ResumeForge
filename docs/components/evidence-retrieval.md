# Knowledge Base, Evidence Retriever & Gap Analyzer (Feature C)

This is the **RAG** part of ResumeForge and the reason it doesn't hallucinate:
the writer only ever sees evidence that was retrieved from the user's own profile.

## Knowledge base

| Setting | Value (as implemented) |
|---|---|
| Vector store | `profile_items.embedding vector(384)` in Postgres via pgvector ([ADR 0003](../decisions/0003-database.md)), queried per `user_id` |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` run with **fastembed/ONNX** ([ADR 0006](../decisions/0006-fastembed-embeddings.md)); `bge-small-en-v1.5` is a drop-in upgrade |
| Chunk unit | One profile item: each bullet, each skill, each certification, each project |
| Chunk text | Contextualised: `"[Project: Study Buddy] Cut lookup time by 60% Skills: ChromaDB"`, so a bullet keeps its parent context (`app/rag/chunking.py`) |
| Indexing | On every create, update or import; a parent's edit re-embeds its bullets (`app/rag/indexer.py`). Failures leave NULL for `python -m app.rag.backfill` |

Sanity check with the real model: "containerisation with Docker" vs "Deployed
services in containers on Kubernetes" → **0.55** (Partial), vs "Won a chess
tournament" → **−0.07**.

## Evidence Retriever (node 3, no LLM)

For each requirement:

Implemented in `app/rag/retriever.py`. The scoring function `rank()` is pure
and unit-tested.

1. **Query text**: `"Experience using <name>, <aliases>"` for skills; the
   posting's own wording for qualifications and experience.
2. **Vector search**: pgvector cosine distance, top-k = 8, within `user_id`.
3. **Candidates** = the vector top-k ∪ every item that **explicitly names** the
   skill (profiles are small, so this is cheap). An unembedded item can still
   be found this way.
4. **Explicit-mention boost**: +0.15, and at least 0.62 (a Match), when the item's text or
   skill tags name the skill or an *unambiguous* alias. Ambiguous aliases
   ("testing", "agents", "containers") never count as a mention, so
   "containers" can't silently become "Docker". That keeps the truthfulness rule.
5. **Recency boost**: +0.03 for current items or items from the last 2 years. Bullets inherit their parent's dates.
6. Keep the top 3 hits with score ≥ 0.25 as `EvidenceHit {evidence_id, score, snippet, keyword_match}`.
7. *(Not yet)* Cross-encoder re-rank on the top 8.

## Gap Analyzer (node 4)

Labels each requirement using the best hit's score:

| Label | Rule (initial thresholds, tune in testing) | Meaning |
|---|---|---|
| **Matched** | best ≥ 0.60, or exact skill-tag match | Strong evidence; highlight it |
| **Partial** | 0.40 ≤ best < 0.60 | Related evidence; writer may frame it carefully ("worked with containers" ≠ "Docker") |
| **Missing** | best < 0.40 | No evidence → ask the user |

Implemented in `app/rag/gaps.py`. It also computes a **fit score**: the
weighted share of requirements covered, where required = 1.0, preferred = 0.5
and partial counts half.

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
