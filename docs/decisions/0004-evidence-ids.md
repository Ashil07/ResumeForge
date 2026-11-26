# 0004 — Every generated bullet must carry evidence IDs

**Status:** Accepted

## Context
The core promise is "never invent qualifications". A prompt that says "don't
hallucinate" isn't enough. The guarantee has to be structural.

## Decision
- Every profile item, down to individual bullets, has a stable `evidence_id`.
- The `Bullet` schema requires `evidence_ids` with at least one entry.
- The Fact Validator rejects any bullet whose IDs don't exist or whose content
  isn't supported by the cited items.
- Unsupported bullets can't be exported. They're removed or shown in red with a reason.
- Agents never write to the profile. New facts enter only through user confirmation.

## Consequences
- Provenance can be shown in the UI ("from: Study Buddy project").
- Profile items must be stored at bullet granularity.
- Some generated text will be less flashy. That's intended.
