import uuid
from typing import Literal

from fastapi import APIRouter, Response

from app.api.deps import CurrentUser, SessionDep, rate_limited
from app.models.versions import EditRequest, Version, VersionDiff, VersionSummary
from app.services.versions import VersionService

router = APIRouter(tags=["versions"])

MEDIA = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.get("/applications/{app_id}/versions", response_model=list[VersionSummary])
async def list_versions(app_id: uuid.UUID, user: CurrentUser, session: SessionDep):
    return await VersionService(session).list(user.id, app_id)


@router.get("/versions/{version_id}", response_model=Version)
async def get_version(version_id: uuid.UUID, user: CurrentUser, session: SessionDep):
    return await VersionService(session).get(user.id, version_id)


@router.post("/versions/{version_id}/edit", response_model=Version, status_code=201)
async def edit_version(
    version_id: uuid.UUID, body: EditRequest, user: CurrentUser, session: SessionDep
):
    """Edit or delete bullets. Creates a new revision; the original is untouched."""
    return await VersionService(session).edit(user.id, version_id, body)


@router.get("/versions/{version_id}/diff", response_model=VersionDiff)
async def diff_versions(
    version_id: uuid.UUID, against: uuid.UUID, user: CurrentUser, session: SessionDep
):
    return await VersionService(session).diff(user.id, version_id, against)


@router.post(
    "/versions/{version_id}/export", response_model=Version, dependencies=[rate_limited("export")]
)
async def export_version(version_id: uuid.UUID, user: CurrentUser, session: SessionDep):
    """Render PDF + DOCX and run the parseability check. Exported versions are immutable."""
    return await VersionService(session).export(user.id, version_id)


@router.get("/versions/{version_id}/files/{fmt}")
async def download(
    version_id: uuid.UUID, fmt: Literal["pdf", "docx"], user: CurrentUser, session: SessionDep
):
    data, filename = await VersionService(session).file(user.id, version_id, fmt)
    return Response(
        content=data,
        media_type=MEDIA[fmt],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
