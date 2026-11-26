# Fact Validator (Feature D — the truthfulness guard)

## What it does
Checks every claim in the draft against the evidence it cites and blocks
anything unsupported. This is the component that makes ResumeForge different
from a generic AI resume writer.

## Inputs / Outputs
- **In:** `ResumeDraft` (bullets with `evidence_ids`), the `CareerProfile`.
- **Out:** `ValidationReport` — per bullet: `supported | partially_supported |
  unsupported`, the reason, and the offending span.

## How it works — two layers

**Layer 1: deterministic checks (cheap, run first)**
1. Every bullet has ≥ 1 `evidence_id`, and every ID exists in this user's profile.
2. Every **number** in the bullet (`60%`, `200+`, `3 months`) appears in the cited
   evidence (allowing simple formatting differences).
3. Every **skill/tool** named in the bullet is in the cited evidence *or* in the
   user's skills list.
4. Job titles, company names, dates and degrees match the profile exactly.

**Layer 2: LLM judge (for meaning)**
For bullets that pass layer 1, an LLM is asked a narrow question:
*"Given ONLY this evidence, is every statement in this bullet supported? List
any unsupported statement."* Output is structured (`supported: bool`,
`unsupported_spans: [...]`). Use a different/stronger model than the writer
where budget allows, and temperature 0.

## What happens with the result
- `unsupported` bullets → routed back to the writer with the reason (see the
  routing logic in [../03-agent-workflow.md](../03-agent-workflow.md)).
- If still unsupported at max rounds → bullet is **removed** from the export and
  shown in red in Resume Studio with the reason. The user may fix it by adding
  the real fact to their profile.
- The summary and skills sections are validated the same way.

## Examples

| Bullet | Evidence | Verdict |
|---|---|---|
| "Deployed the app with Docker on AWS" | "Deployed the app on Render" | ❌ unsupported: Docker, AWS |
| "Improved latency by 40%" | "Reduced response time from 2s to 1.2s" | ✅ (40% derivable) |
| "Led a team of 5" | "Worked in a team of 5" | ❌ unsupported: "Led" |

## How to test
A hand-built adversarial set: correct bullets, subtly inflated bullets, invented
tools, wrong numbers. Target: catch ≥ 95% of unsupported bullets with < 10%
false alarms. This metric is the project's headline quality number.
