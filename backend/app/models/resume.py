"""Generation contracts: plan, draft, critique, validation, ATS (docs/04-data-model.md)."""

from typing import Literal

from pydantic import BaseModel, Field

# --- plan -------------------------------------------------------------------


class PlannedEntry(BaseModel):
    item_id: str  # a project / experience / education evidence_id
    bullet_ids: list[str] = []  # the item's own bullets chosen as source material
    bullet_budget: int = 0
    covers: list[str] = []  # requirement ids this entry should demonstrate


class PlannedSection(BaseModel):
    name: Literal[
        "Education",
        "Skills",
        "Experience",
        "Projects",
        "Certifications",
        "Achievements",
        "Hackathons",
    ]
    entries: list[PlannedEntry] = []


class ResumePlan(BaseModel):
    sections: list[PlannedSection]
    skill_ids: list[str] = []  # skill evidence_ids to list, most relevant first
    target_words: int = 550
    notes: list[str] = []


# --- draft ------------------------------------------------------------------


class Bullet(BaseModel):
    id: str
    text: str
    evidence_ids: list[str] = Field(min_length=1)  # ADR 0004: never empty
    requirements_covered: list[str] = []
    origin: Literal["ai", "extractive", "user_edit"] = "extractive"


class ResumeEntry(BaseModel):
    item_id: str
    title: str
    dates: str | None = None
    bullets: list[Bullet] = []


class ResumeSection(BaseModel):
    name: str
    entries: list[ResumeEntry] = []


class ResumeDraft(BaseModel):
    name: str | None = None
    contact: list[str] = []  # email, phone, links (plain text, ATS-safe)
    summary: Bullet | None = None
    skills: list[str] = []
    skill_evidence_ids: list[str] = []
    sections: list[ResumeSection] = []

    def bullets(self) -> list[Bullet]:
        out = [self.summary] if self.summary else []
        for s in self.sections:
            for e in s.entries:
                out.extend(e.bullets)
        return out

    def plain_text(self) -> str:
        lines = [self.name or "", " | ".join(self.contact)]
        if self.summary:
            lines += ["Summary", self.summary.text]
        if self.skills:
            lines += ["Skills", ", ".join(self.skills)]
        for s in self.sections:
            lines.append(s.name)
            for e in s.entries:
                lines.append(f"{e.title} {e.dates or ''}".strip())
                lines += [f"• {b.text}" for b in e.bullets]
        return "\n".join(line for line in lines if line)


# --- quality ----------------------------------------------------------------


class CritiqueNote(BaseModel):
    bullet_id: str
    issue: str
    suggestion: str


class Critique(BaseModel):
    quality_score: float  # 0..1
    notes: list[CritiqueNote] = []


Verdict = Literal["supported", "partially_supported", "unsupported"]


class ClaimCheck(BaseModel):
    bullet_id: str
    verdict: Verdict
    unsupported_spans: list[str] = []
    reason: str | None = None
    layer: Literal["rules", "llm"] = "rules"


class ValidationReport(BaseModel):
    checks: list[ClaimCheck] = []
    llm_judge_used: bool = False

    @property
    def unsupported(self) -> list[ClaimCheck]:
        return [c for c in self.checks if c.verdict == "unsupported"]


class ATSCheck(BaseModel):
    name: str
    label: str
    score: float | None  # 0..1; None = not measurable yet (e.g. parseability before render)
    weight: float
    details: dict = {}


class ATSReport(BaseModel):
    total: int  # 0..100, an *estimate*
    checks: list[ATSCheck]
    missing_keywords: list[str] = []
    fixes: list[str] = []
