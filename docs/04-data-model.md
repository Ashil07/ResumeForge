# 04 — Data Model & Agent Contracts

Two kinds of data:
1. **Stored data** — what lives in the database.
2. **Contracts** — the Pydantic models agents pass to each other through the
   LangGraph state. These are the "API" between nodes; changing one is a
   breaking change.

All models live in `backend/app/models/`.

## Stored data

```mermaid
erDiagram
    USER ||--|| CAREER_PROFILE : owns
    CAREER_PROFILE ||--o{ PROFILE_ITEM : contains
    USER ||--o{ APPLICATION : creates
    APPLICATION ||--o{ RESUME_VERSION : has
    APPLICATION ||--o| JD_ANALYSIS : cached
    RESUME_VERSION ||--o{ EXPORT_FILE : produces
    PROFILE_ITEM ||--|| VECTOR : "embedded as"
```

| Collection / table | Key fields |
|---|---|
| `users` | `id, email, password_hash, created_at` |
| `career_profiles` | `user_id, personal{name, email, phone, location, links[]}, updated_at` |
| `profile_items` | `id (evidence_id), user_id, type, parent_id, data{}, skills[], start_date, end_date, source (manual / import / gap_answer), updated_at` |
| `applications` | `id, user_id, company, role, jd_text, jd_hash, status, created_at` |
| `jd_analyses` | `jd_hash, analysis JSON, requirements JSON` (cache) |
| `resume_versions` | `id, application_id, revision, draft JSON, ats JSON, validation JSON, profile_hash, exported_at` |
| `export_files` | `version_id, format (pdf / docx), path, size` |
| ChromaDB `profile_items` | `id = evidence_id, embedding, document = contextualised text, metadata{user_id, type, parent_id, skills, dates}` |
| LangGraph checkpoints | managed by the checkpointer, keyed by `thread_id = application_id` |

`type` ∈ `education | skill | project | project_bullet | experience |
experience_bullet | certification | achievement | hackathon | link`.

> MongoDB fits the nested, evolving profile shape naturally. PostgreSQL +
> pgvector would let one database hold both the data and the vectors. See
> [decisions/0003-database.md](decisions/0003-database.md).

## Agent contracts

```python
from pydantic import BaseModel, Field
from typing import Literal

# --- profile ------------------------------------------------------------
class ProfileItem(BaseModel):
    id: str                          # evidence_id, e.g. "proj_sb.b1"
    type: str
    parent_id: str | None = None
    text: str                        # raw fact as the user stated it
    skills: list[str] = []
    start_date: str | None = None    # "2025-06"
    end_date: str | None = None
    source: Literal["manual", "import", "gap_answer"] = "manual"

class CareerProfile(BaseModel):
    user_id: str
    personal: dict
    items: list[ProfileItem]

# --- job description ----------------------------------------------------
class JDAnalysis(BaseModel):
    title: str
    company: str | None
    seniority: Literal["intern", "entry", "mid", "senior", "unknown"]
    domain: str | None
    responsibilities: list[str]
    required_skills: list[str]
    preferred_skills: list[str]
    qualifications: list[str]
    experience_requirements: list[str]
    keywords: list[str]

class Requirement(BaseModel):
    id: str                          # "r1"
    name: str                        # canonical, lower-case
    aliases: list[str] = []
    priority: Literal["required", "preferred"]
    category: Literal["technical_skill", "tool", "qualification",
                      "experience", "soft_skill", "responsibility"]
    weight: float

# --- retrieval & gaps ---------------------------------------------------
class EvidenceHit(BaseModel):
    evidence_id: str
    score: float                     # 0..1 after boosts
    snippet: str

class GapItem(BaseModel):
    requirement_id: str
    label: Literal["matched", "partial", "missing"]
    best_evidence: list[str] = []
    question: str | None = None      # only for "missing"

class GapReport(BaseModel):
    items: list[GapItem]

class GapAnswer(BaseModel):
    requirement_id: str
    has_experience: bool
    details: str | None = None       # becomes a new ProfileItem if confirmed

# --- generation ---------------------------------------------------------
class PlannedSection(BaseModel):
    name: str                        # "Projects"
    item_ids: list[str]
    bullet_budget: dict[str, int]    # item_id -> max bullets

class ResumePlan(BaseModel):
    sections: list[PlannedSection]
    target_words: int
    notes: list[str] = []

class Bullet(BaseModel):
    id: str
    text: str
    evidence_ids: list[str] = Field(min_length=1)
    requirements_covered: list[str] = []
    origin: Literal["ai", "user_edit"] = "ai"

class ResumeSection(BaseModel):
    name: str
    entries: list[dict]              # heading/subheading/dates + bullets: list[Bullet]

class ResumeDraft(BaseModel):
    summary: Bullet
    skills: list[str]
    sections: list[ResumeSection]

# --- quality & truth ----------------------------------------------------
class CritiqueNote(BaseModel):
    bullet_id: str
    issue: str
    suggestion: str

class Critique(BaseModel):
    quality_score: float             # 0..1
    notes: list[CritiqueNote]

class ClaimCheck(BaseModel):
    bullet_id: str
    verdict: Literal["supported", "partially_supported", "unsupported"]
    unsupported_spans: list[str] = []
    reason: str | None = None

class ValidationReport(BaseModel):
    checks: list[ClaimCheck]
    @property
    def unsupported_claims(self) -> list[ClaimCheck]:
        return [c for c in self.checks if c.verdict == "unsupported"]

# --- ATS ----------------------------------------------------------------
class ATSCheck(BaseModel):
    name: str                        # "keyword_match"
    score: float                     # 0..1
    weight: float                    # 0.35
    details: dict

class ATSReport(BaseModel):
    total: int                       # 0..100, an estimate
    checks: list[ATSCheck]
    missing_keywords: list[str]
    fixes: list[str]                 # human-readable, actionable
```

## Contract rules
1. Every LLM-backed node returns exactly one of these models via structured output.
2. `Bullet.evidence_ids` is required and non-empty — the schema itself enforces
   part of the truthfulness rule.
3. IDs are stable strings, never list positions.
4. Version the contracts: when one changes, bump a `schema_version` stored with
   each `resume_version`.
