# 0006 — Run the embedding model with fastembed (ONNX), store vectors in pgvector

**Status:** Accepted (2026-11-26)

## Context
The design calls for Sentence-Transformers `all-MiniLM-L6-v2` (384-dim). The
`sentence-transformers` package pulls in PyTorch, a download of several hundred
MB (more with CUDA wheels) that slows installs and CI. ADR 0003 moved vectors
into Postgres, so ChromaDB is no longer needed either.

## Decision
- Run the **same model** (`sentence-transformers/all-MiniLM-L6-v2`) through
  **fastembed**, which uses ONNX Runtime. The install is tens of MB and needs
  no PyTorch. The model (~90 MB) downloads on first use.
- Store vectors in `profile_items.embedding vector(384)`. Normalise them, so
  cosine similarity = dot product.
- The embedder is pluggable (`EMBEDDING_BACKEND`):
  - `fastembed`: the real model, used by default;
  - `hash`: a deterministic feature-hashing embedder for tests and offline
    work. It captures no meaning.
- Each profile item is embedded on create, update and import, and a parent's
  edit re-embeds its bullets. If embedding fails, the save still succeeds,
  with `embedding = NULL`. `python -m app.rag.backfill` fills those rows later.

## Consequences
- Swapping to `bge-small-en-v1.5` (also 384-dim) is a config change plus a backfill.
- A model of a different dimension needs a migration of the vector column.
- Tests never download models.
