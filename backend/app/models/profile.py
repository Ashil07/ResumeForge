"""Career profile models (Feature A, docs/components/career-profile.md)."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

ItemType = Literal[
    "education",
    "skill",
    "project",
    "project_bullet",
    "experience",
    "experience_bullet",
    "certification",
    "achievement",
    "hackathon",
    "link",
]
Source = Literal["manual", "import", "gap_answer"]

# A bullet must hang off a parent of this type; every other type is top-level.
BULLET_PARENT: dict[str, str] = {
    "project_bullet": "project",
    "experience_bullet": "experience",
}

# "2025" or "2025-06"
PartialDate = Annotated[str, StringConstraints(pattern=r"^\d{4}(-(0[1-9]|1[0-2]))?$")]


def _normalise_skills(values: list[str]) -> list[str]:
    seen: dict[str, None] = {}
    for v in values:
        v = " ".join(v.split()).strip()
        if v and v.lower() not in {s.lower() for s in seen}:
            seen[v] = None
    return list(seen)


SkillList = Annotated[
    list[Annotated[str, Field(max_length=100)]], AfterValidator(_normalise_skills)
]


class Link(BaseModel):
    label: str = Field(max_length=50)
    url: str = Field(max_length=500)


class PersonalInfo(BaseModel):
    name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=200)
    headline: str | None = Field(default=None, max_length=300)
    links: list[Link] = []


class ProfileItemFields(BaseModel):
    """Fields a user can set on any item."""

    text: str = Field(min_length=1, max_length=4000)
    data: dict[str, Any] = {}
    skills: SkillList = []
    start_date: PartialDate | None = None
    end_date: PartialDate | None = None
    position: int = 0


class ProfileItemCreate(ProfileItemFields):
    type: ItemType
    parent_id: str | None = None


class ProfileItemUpdate(BaseModel):
    """PATCH body: only the fields that are sent are changed. Type/parent are fixed."""

    text: str | None = Field(default=None, min_length=1, max_length=4000)
    data: dict[str, Any] | None = None
    skills: SkillList | None = None
    start_date: PartialDate | None = None
    end_date: PartialDate | None = None
    position: int | None = None


class ProfileItem(ProfileItemFields):
    """A stored piece of evidence. `id` is the evidence_id (ADR 0004)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    type: ItemType
    parent_id: str | None
    source: Source
    created_at: datetime
    updated_at: datetime


class CareerProfile(BaseModel):
    personal: PersonalInfo
    items: list[ProfileItem]


class ProfileCompletion(BaseModel):
    percent: int
    sections: dict[str, bool]
    missing: list[str]


# --- Resume import (docs/components/resume-parser.md) --------------------


class DraftItem(ProfileItemFields):
    """An item parsed from an uploaded resume, not yet saved.

    `temp_id`/`parent_temp_id` link bullets to their parent inside the draft;
    real evidence IDs are assigned only when the user confirms the import.
    """

    temp_id: str
    parent_temp_id: str | None = None
    type: ItemType


class ProfileDraft(BaseModel):
    personal: PersonalInfo
    items: list[DraftItem]
    warnings: list[str] = []
    sections_found: list[str] = []
