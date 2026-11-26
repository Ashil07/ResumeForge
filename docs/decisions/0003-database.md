# 0003 — Primary database: MongoDB vs PostgreSQL

**Status:** Open (decide before Phase 1)

## Context
v1 chose MongoDB. v2 lists "MongoDB or PostgreSQL / Supabase". The data is a
nested, evolving profile plus relational-ish applications and versions.

## Options

| | MongoDB (+ ChromaDB) | PostgreSQL / Supabase (+ pgvector) |
|---|---|---|
| Profile shape | Natural fit for nested documents | JSONB columns work well too |
| Vectors | Separate ChromaDB store to keep in sync | **Same database**: one transaction updates the row and its vector |
| Auth | Build it yourself | Supabase gives auth for free |
| LangGraph checkpointer | `MongoDBSaver` | `PostgresSaver` |
| Free hosting | MongoDB Atlas free tier | Supabase free tier |
| Learning value | Document DB | SQL + vector search in one |

## Recommendation (to confirm)
**PostgreSQL on Supabase with pgvector.** It gives one store to keep consistent
(profile items and their embeddings), built-in auth, and an official LangGraph
checkpointer. ChromaDB remains the simplest option for local prototyping in
Phase 2 if Supabase setup slows things down. The repository layer hides the
choice either way.

## Consequences
Whichever is chosen, only `backend/app/repositories/` should change if we switch later.
