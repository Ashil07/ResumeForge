import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import CurrentUser, SessionDep, rate_limited
from app.db.session import get_sessionmaker
from app.models.runs import GenerateRequest, ResumeRequest, RunSummary, RunView
from app.services.runs import RunService

router = APIRouter(tags=["generation"])

SessionMakerDep = Annotated[async_sessionmaker[AsyncSession], Depends(get_sessionmaker)]
SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


def _service(request: Request, session: AsyncSession, sm: async_sessionmaker) -> RunService:
    return RunService(session, sm, request.app.state.graph)


@router.post(
    "/applications/{app_id}/generate",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
    dependencies=[rate_limited("generate")],
)
async def generate(
    app_id: uuid.UUID,
    body: GenerateRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    sm: SessionMakerDep,
):
    """Start a tailoring run. Streams node progress until it needs input or finishes."""
    service = _service(request, session, sm)
    run, state = await service.start(user.id, app_id, body)
    return StreamingResponse(
        service.stream(user.id, run, state), media_type="text/event-stream", headers=SSE_HEADERS
    )


@router.post(
    "/runs/{run_id}/resume",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
    dependencies=[rate_limited("generate")],
)
async def resume(
    run_id: uuid.UUID,
    body: ResumeRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    sm: SessionMakerDep,
):
    """Answer gap questions or a review, then keep streaming."""
    service = _service(request, session, sm)
    run, command = await service.prepare_resume(user.id, run_id, body)
    return StreamingResponse(
        service.stream(user.id, run, command), media_type="text/event-stream", headers=SSE_HEADERS
    )


@router.get("/runs/{run_id}", response_model=RunView)
async def get_run(
    run_id: uuid.UUID, request: Request, user: CurrentUser, session: SessionDep, sm: SessionMakerDep
):
    return await _service(request, session, sm).get(user.id, run_id)


@router.get("/applications/{app_id}/runs", response_model=list[RunSummary])
async def list_runs(
    app_id: uuid.UUID, request: Request, user: CurrentUser, session: SessionDep, sm: SessionMakerDep
):
    return await _service(request, session, sm).list_for_application(user.id, app_id)
