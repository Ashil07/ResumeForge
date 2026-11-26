import uuid

from fastapi import APIRouter, Form, Request, Response, UploadFile, status

from app.agents.cleanup import delete_threads, run_ids
from app.api.deps import CurrentUser, SessionDep, rate_limited
from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.models.applications import (
    Application,
    ApplicationCreate,
    ApplicationSummary,
    ApplicationUpdate,
)
from app.parsing.extract import extract_text
from app.services.applications import ApplicationService

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", response_model=Application, status_code=status.HTTP_201_CREATED)
async def create(body: ApplicationCreate, user: CurrentUser, session: SessionDep):
    return await ApplicationService(session).create(user.id, body)


@router.post(
    "/from-file",
    response_model=Application,
    status_code=status.HTTP_201_CREATED,
    dependencies=[rate_limited("upload")],
)
async def create_from_file(
    file: UploadFile,
    user: CurrentUser,
    session: SessionDep,
    company: str | None = Form(default=None),
    role: str | None = Form(default=None),
):
    """Create an application from a JD PDF/DOCX."""
    limit = get_settings().max_upload_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise ValidationFailed(f"File is larger than {get_settings().max_upload_mb} MB")
    text = extract_text(file.filename or "upload", content)
    body = ApplicationCreate(company=company, role=role, jd_text=text[:30_000])
    return await ApplicationService(session).create(user.id, body)


@router.get("", response_model=list[ApplicationSummary])
async def list_applications(user: CurrentUser, session: SessionDep):
    return await ApplicationService(session).list(user.id)


@router.get("/{app_id}", response_model=Application)
async def get_application(app_id: uuid.UUID, user: CurrentUser, session: SessionDep):
    return await ApplicationService(session).get(user.id, app_id)


@router.patch("/{app_id}", response_model=Application)
async def update(
    app_id: uuid.UUID, body: ApplicationUpdate, user: CurrentUser, session: SessionDep
):
    return await ApplicationService(session).update(user.id, app_id, body)


@router.delete("/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(app_id: uuid.UUID, request: Request, user: CurrentUser, session: SessionDep):
    ids = await run_ids(session, user.id, app_id)
    await ApplicationService(session).delete(user.id, app_id)
    await delete_threads(request.app.state.graph, ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{app_id}/analyze", response_model=Application, dependencies=[rate_limited("analyze")]
)
async def analyze(app_id: uuid.UUID, user: CurrentUser, session: SessionDep):
    """JD analysis -> evidence retrieval -> gap report (Job Analysis page)."""
    return await ApplicationService(session).analyze(user.id, app_id)
