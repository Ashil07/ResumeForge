# Human Review & Resume Studio (Feature E)

## What it does
Gives the user full control over the generated resume before export. It is
both the `human_review` interrupt in the graph and the *Resume Studio* page.

## Layout
- **Left:** chat panel (gap questions, instructions like "make it one page").
- **Centre:** editable resume — every bullet is its own block.
- **Right:** live ATS score with breakdown, and validation flags.

## Actions

| Action | What happens on the backend |
|---|---|
| Edit text manually | Bullet saved as `origin: "user_edit"`; re-validated against evidence (warning only — the user is the authority on their own facts, but they're prompted to add new facts to the profile) |
| Improve this bullet | Scoped call: writer → fact validator → ATS rescore for that bullet only |
| Regenerate section | Same, scoped to a section, using the plan's budget |
| Accept / reject suggestion | Critic/ATS suggestions are shown as pending diffs; accept applies, reject dismisses |
| Compare | Side-by-side diff: original profile text ↔ tailored bullet, or revision N ↔ N-1 |
| Approve | Resumes the graph → renderer → parseability check → version saved |

## Key decisions
- **Bullet-level blocks**, each carrying its `evidence_ids`, so provenance is
  visible ("ⓘ from: Study Buddy project") and edits stay traceable.
- Scoped regeneration avoids re-running the whole graph (faster, cheaper, and
  doesn't destroy edits elsewhere).
- Every change creates a new revision in the version history — nothing is lost.

## How to test
E2E (Playwright): generate → edit bullet → regenerate section → approve → file
downloaded; assert untouched bullets are unchanged after a scoped regeneration.
