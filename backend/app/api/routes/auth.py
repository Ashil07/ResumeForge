from fastapi import APIRouter, Request, Response, status

from app.agents.cleanup import delete_threads, run_ids
from app.api.deps import CurrentUser, SessionDep
from app.core import ratelimit
from app.models.auth import (
    DeleteAccountRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, request: Request, session: SessionDep):
    ratelimit.check("register_ip", ratelimit.client_ip(request))
    return await AuthService(session).register(body.email, body.password)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request, session: SessionDep):
    # Per IP (one attacker, many accounts) and per email (many IPs, one account).
    ratelimit.check("login_ip", ratelimit.client_ip(request))
    ratelimit.check("login_email", body.email)
    token = await AuthService(session).login(body.email, body.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.post("/me/delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    body: DeleteAccountRequest, request: Request, user: CurrentUser, session: SessionDep
):
    """Permanently delete the account and all its data (requires the password),
    including LangGraph checkpoints, which hold profile snapshots."""
    ids = await run_ids(session, user.id)
    await AuthService(session).delete_account(user, body.password)
    await delete_threads(request.app.state.graph, ids)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
