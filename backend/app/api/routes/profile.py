from fastapi import APIRouter, Response, UploadFile, status

from app.api.deps import CurrentUser, SessionDep, rate_limited
from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.models.profile import (
    CareerProfile,
    PersonalInfo,
    ProfileCompletion,
    ProfileDraft,
    ProfileItem,
    ProfileItemCreate,
    ProfileItemUpdate,
)
from app.parsing.resume_parser import parse_resume
from app.services.profile import ProfileService

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=CareerProfile)
async def get_profile(user: CurrentUser, session: SessionDep):
    return await ProfileService(session).get_profile(user.id)


@router.put("/personal", response_model=PersonalInfo)
async def update_personal(body: PersonalInfo, user: CurrentUser, session: SessionDep):
    return await ProfileService(session).update_personal(user.id, body)


@router.get("/completion", response_model=ProfileCompletion)
async def completion(user: CurrentUser, session: SessionDep):
    return await ProfileService(session).completion(user.id)


@router.post("/items", response_model=ProfileItem, status_code=status.HTTP_201_CREATED)
async def add_item(body: ProfileItemCreate, user: CurrentUser, session: SessionDep):
    return await ProfileService(session).add_item(user.id, body)


@router.patch("/items/{item_id}", response_model=ProfileItem)
async def update_item(
    item_id: str, body: ProfileItemUpdate, user: CurrentUser, session: SessionDep
):
    return await ProfileService(session).update_item(user.id, item_id, body)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: str, user: CurrentUser, session: SessionDep):
    await ProfileService(session).delete_item(user.id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/import", response_model=ProfileDraft, dependencies=[rate_limited("upload")])
async def import_resume(file: UploadFile, user: CurrentUser):
    """Parse an uploaded PDF/DOCX into a draft. Nothing is saved until /import/confirm."""
    limit = get_settings().max_upload_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise ValidationFailed(f"File is larger than {get_settings().max_upload_mb} MB")
    return parse_resume(file.filename or "upload", content)


@router.post("/import/confirm", response_model=CareerProfile)
async def confirm_import(draft: ProfileDraft, user: CurrentUser, session: SessionDep):
    return await ProfileService(session).import_draft(user.id, draft)
