# 05 — ATS Compatibility Scoring

> **This is an estimate.** There is no universal ATS score — every company's
> system works differently. The UI must say *"Estimated ATS compatibility"* and
> never imply a guaranteed pass.

The score is computed by **plain code** (plus embeddings), not by asking an LLM
for a number. The same resume + JD always produces the same score. That is what
makes it explainable.

## The six checks

The weights come from the v1 proposal and are starting values, to be tuned in
testing (Phase 4). The v2 report items — skill coverage, qualification coverage,
missing skills, structure, relevance — map onto these checks.

| # | Check | Weight | What it measures |
|---|---|---|---|
| 1 | **Keyword & skill match** | 35% | Coverage of JD requirements in the resume text, including synonyms |
| 2 | **Semantic relevance** | 20% | Embedding similarity between the resume and the JD |
| 3 | **Parseability** | 15% | How much of the content survives PDF → text extraction |
| 4 | **Structure & format** | 15% | Standard headings, contact info, consistent dates, single column |
| 5 | **Bullet quality** | 10% | Action verbs, measurable results, bullet length |
| 6 | **Keyword-stuffing guard** | 5% | Full marks unless keywords repeat unnaturally |

`total = round(100 × Σ weightᵢ × scoreᵢ)`, where each `scoreᵢ` is between 0 and 1.

## Formulas

**1. Keyword & skill match**
```
covered(r) = 1 if the canonical name or any alias of r appears in the resume
               (case-insensitive, word-boundary, after synonym normalisation)
score₁ = Σ weight(r)·covered(r) / Σ weight(r)      over all requirements
```
Required requirements weigh 1.0 and preferred ones 0.5, so missing a required
skill hurts twice as much. Qualification coverage (degree, years) is reported as
its own line in the breakdown, because it can't be fixed by rewording.

**2. Semantic relevance**
```
score₂ = clamp((cos(embed(resume_text), embed(jd_core)) − 0.30) / 0.45, 0, 1)
```
`jd_core` is the responsibilities and requirements, with boilerplate removed.
Raw cosine values for related documents usually fall between 0.3 and 0.75, so
they are rescaled to 0..1.

**3. Parseability** (from the renderer's read-back check)
```
score₃ = 0.5·(headings found in order / headings) + 0.4·(bullets recovered / bullets) + 0.1·(contact fields extracted)
```
Before export, a preview render is used.

**4. Structure & format.** The average of these pass/fail checks: standard
section headings · email and phone present · consistent date format · dates
present on experience/education · single column · length within target (1 page
for intern/entry level).

**5. Bullet quality**
```
per bullet: 0.4·starts_with_action_verb + 0.4·has_number + 0.2·(8 ≤ words ≤ 30)
score₅ = mean over bullets
```
Optionally, this is blended 50/50 with the Critic's `quality_score`.

**6. Keyword-stuffing guard**
```
density(k) = occurrences(k) / total_words
score₆ = 1 − min(1, Σ max(0, occurrences(k) − 3) / 5)
```
Any keyword that appears more than 3 times (outside the skills list) costs
points. This stops the writer loop from gaming check 1.

## Turning the score into fixes

Every check returns `details`, which are turned into concrete fixes:

| Detail | Fix shown to user |
|---|---|
| Required skill `docker` uncovered but **Matched** in profile | "Mention Docker in your *Study Buddy* project bullet — your profile shows you used it." |
| Required skill uncovered and **Missing** in profile | "The job requires Kubernetes and your profile has no evidence of it. Add it if you've used it." (never auto-added) |
| Bullet without a number | "Add a measurable result to: *Built a chatbot…*" |
| Inconsistent dates | "Use one date format: *Jun 2025 – Aug 2025*." |

## Worked example

AI Engineer Intern JD. There are 5 requirements: python, langgraph, rag
(required, 1.0 each), docker (preferred, 0.5), and B.Tech CS (required, 1.0).
Total weight is 4.5.

| Check | Raw result | Score | × Weight | Points |
|---|---|---|---|---|
| Keyword match | python, langgraph, rag, B.Tech covered; docker not → 4.0 / 4.5 | 0.89 | 0.35 | 31.1 |
| Semantic | cosine 0.62 → (0.62−0.30)/0.45 | 0.71 | 0.20 | 14.2 |
| Parseability | all headings, 19/20 bullets, contact OK → 0.5 + 0.38 + 0.1 | 0.98 | 0.15 | 14.7 |
| Structure | 5 of 6 pass (dates inconsistent) | 0.83 | 0.15 | 12.5 |
| Bullet quality | mean 0.78 | 0.78 | 0.10 | 7.8 |
| Stuffing guard | no keyword > 3× | 1.00 | 0.05 | 5.0 |
| **Total** | | | | **85 / 100** |

The fixes would be: mention Docker (if the profile supports it) and make the
date format consistent.

## Loop interaction

`ats_scorer` runs after `fact_validator`. If `total < target_score` (default 80)
and rounds remain, the fixes go back to the writer. The writer may only act on a
fix if the evidence supports it. Coverage gained by inventing content is
impossible, because the Fact Validator would reject it.

## Tuning plan (Phase 4)
Collect around 30 (resume, JD) pairs that humans have rated "strong fit / weak
fit". Adjust the weights and thresholds until the score ranks them the way the
humans did. Record every weight change in an ADR.
