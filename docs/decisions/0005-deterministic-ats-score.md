# 0005 — Compute the ATS score in code, not with an LLM

**Status:** Accepted

## Context
Asking an LLM "score this resume out of 100" gives numbers that drift between
calls and can't be explained.

## Decision
The six checks in [05-ats-scoring.md](../05-ats-scoring.md) are implemented as
deterministic functions (string matching, embeddings, PDF read-back, rule
checks). An LLM is used only optionally inside "bullet quality", through the
Critic's score.

## Consequences
- The same input always gives the same score, so it can be unit-tested.
- Every point lost maps to a specific, explainable fix.
- Weights need tuning against human judgements (Phase 4), recorded in new ADRs.
