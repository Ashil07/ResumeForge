# Master Career Profile (Feature A)

## What it does
Stores everything about the candidate in one structured, editable place. It is
the **only source of truth** the agents may draw claims from.

## Inputs / Outputs
- **In:** manual form entries, parsed resume imports (after user confirmation),
  confirmed gap answers from the tailoring flow.
- **Out:** a `CareerProfile` object (see [../04-data-model.md](../04-data-model.md)) and,
  for every item, a vector in the knowledge base keyed by the item's `evidence_id`.

## Sections
Personal info · Education · Technical skills · Soft skills · Projects ·
Internships & work experience · Certifications · Achievements · Hackathons &
competitions · Links (GitHub, portfolio, LinkedIn).

## How it works
1. Each item (a project, an experience, *each bullet* inside them, a skill, a
   certification) gets a stable ID such as `proj_7f3a`, `proj_7f3a.b2`.
2. On create/update the service writes the item to the primary DB, then
   **re-embeds just that item** and upserts it in ChromaDB with metadata
   `{user_id, item_type, parent_id, updated_at}`.
3. On delete, the DB row *and* its vectors are removed.
4. Profile completion % = filled sections weighted by importance (shown on the Dashboard).

## Key decisions
- **Bullet-level granularity.** Retrieval and provenance work per bullet, not per
  project, so the writer can cite exactly what supports a claim.
- **Agents never write here.** Only user actions do. A gap answer becomes a
  profile item only after the user confirms it, and it is tagged
  `source: "gap_answer"`.
- **Raw facts, not polished prose.** Store what happened, with numbers if known.
  Tailored phrasing lives in resume versions.

## Edge cases
- Duplicate skills with different spellings → normalised via the synonym map.
- Items with no dates → allowed, but flagged as a structure warning in ATS.
- Very long project descriptions → split into bullet-sized chunks on save.

## How to test
- CRUD round trip; IDs stay stable across edits.
- Updating an item updates exactly one set of vectors; deleting removes them.
- Queries are always scoped by `user_id` (test cross-user leakage explicitly).
