# Architecture Decision Records

Short records of *why* things are the way they are. Add a new numbered file
whenever you make a choice someone might later question. Don't edit an accepted
ADR; supersede it with a new one.

Template: **Status · Context · Decision · Consequences**.

| # | Title | Status |
|---|---|---|
| [0001](0001-v1-to-v2-scope.md) | Scope change from proposal v1 to brief v2 | Accepted |
| [0002](0002-pdf-generation.md) | Use ReportLab (not Typst/LaTeX) for PDF output | Accepted |
| [0003](0003-database.md) | Primary database: PostgreSQL + pgvector | Accepted |
| [0004](0004-evidence-ids.md) | Every generated bullet must carry evidence IDs | Accepted |
| [0005](0005-deterministic-ats-score.md) | Compute the ATS score in code, not with an LLM | Accepted |
| [0006](0006-fastembed-embeddings.md) | Run the embedding model with fastembed, store vectors in pgvector | Accepted |
