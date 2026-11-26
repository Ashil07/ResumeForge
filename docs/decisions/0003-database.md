# 0003 — Primary database: PostgreSQL + pgvector

**Status:** Accepted (2026-11-26). Previously open between MongoDB and PostgreSQL.

## Context
v1 chose MongoDB. v2 listed "MongoDB or PostgreSQL / Supabase". The data is a
nested, evolving profile plus relational-ish applications and versions.

## Options considered

| | MongoDB (+ ChromaDB) | PostgreSQL / Supabase (+ pgvector) |
|---|---|---|
| Profile shape | Natural fit for nested documents | JSONB columns work well too |
| Vectors | Separate ChromaDB store to keep in sync | **Same database**: one transaction updates the row and its vector |
| Auth | Build it yourself | Supabase gives auth for free |
| LangGraph checkpointer | `MongoDBSaver` | `PostgresSaver` |
| Free hosting | MongoDB Atlas free tier | Supabase free tier |

## Decision
Use **PostgreSQL with the pgvector extension**, through SQLAlchemy (async,
asyncpg) and Alembic migrations.

- **Local development:** `docker compose up -d db` runs `pgvector/pgvector:pg17`
  on **port 5433**. That port avoids clashing with any Postgres already
  installed on 5432.
- **Hosting later:** Supabase (managed Postgres + pgvector).
- **Embeddings:** stored in `profile_items.embedding vector(384)`. The column
  exists from the first migration and is filled in Phase 2. ChromaDB is no
  longer needed.
- **Auth:** our own JWT auth for now (works anywhere). Supabase Auth can replace it later.

## Consequences
- One store to keep consistent: deleting an item deletes its vector in the same transaction.
- Integration tests need a real Postgres (`resumeforge_test` database, created
  by `backend/scripts/init-test-db.sql`). They skip when it isn't reachable.
- Only `backend/app/repositories/` and `backend/app/db/` know about the database.
