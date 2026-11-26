"""Job-description contracts (docs/04-data-model.md)."""

from typing import Literal

from pydantic import BaseModel, Field

Seniority = Literal["intern", "entry", "mid", "senior", "unknown"]
Priority = Literal["required", "preferred"]
Category = Literal[
    "technical_skill", "tool", "qualification", "experience", "soft_skill", "responsibility"
]


class JDAnalysis(BaseModel):
    """What the job is asking for. Produced by jd_analyzer (LLM) or the rule-based fallback."""

    title: str = Field(description="Job title, e.g. 'AI Engineer Intern'")
    company: str | None = Field(default=None, description="Hiring company if stated")
    seniority: Seniority = Field(default="unknown")
    domain: str | None = Field(default=None, description="e.g. 'machine learning', 'web'")
    responsibilities: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(
        default_factory=list, description="Skills/tools explicitly required (one per entry)"
    )
    preferred_skills: list[str] = Field(
        default_factory=list, description="Nice-to-have / 'is a plus' skills (one per entry)"
    )
    qualifications: list[str] = Field(
        default_factory=list, description="Degrees, certifications, academic requirements"
    )
    experience_requirements: list[str] = Field(
        default_factory=list, description="e.g. '2+ years of backend development'"
    )
    keywords: list[str] = Field(default_factory=list, description="Important ATS keywords")


class Requirement(BaseModel):
    id: str  # "r1"
    name: str  # canonical, lower-case
    aliases: list[str] = []
    priority: Priority
    category: Category
    weight: float


class JDResult(BaseModel):
    analysis: JDAnalysis
    requirements: list[Requirement]
    method: Literal["llm", "rules"]
    warnings: list[str] = []
