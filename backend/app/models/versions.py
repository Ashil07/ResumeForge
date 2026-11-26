import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class VersionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    application_id: uuid.UUID
    run_id: uuid.UUID | None
    parent_version_id: uuid.UUID | None
    revision: int
    origin: Literal["approved_run", "user_edit"]
    created_at: datetime
    exported_at: datetime | None
    ats_total: int | None = None


class Version(VersionSummary):
    draft: dict[str, Any]
    validation: dict[str, Any] | None
    ats: dict[str, Any] | None
    profile_changed_since: bool = False  # the profile was edited after this version


class BulletEdit(BaseModel):
    bullet_id: str
    text: str | None = Field(default=None, max_length=600)  # None or "" with delete=True
    delete: bool = False


class EditRequest(BaseModel):
    edits: list[BulletEdit] = Field(min_length=1, max_length=50)


class BulletDiff(BaseModel):
    bullet_id: str
    change: Literal["added", "removed", "changed"]
    before: str | None = None
    after: str | None = None


class VersionDiff(BaseModel):
    from_revision: int
    to_revision: int
    bullets: list[BulletDiff]
