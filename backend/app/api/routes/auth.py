from fastapi import APIRouter, status

from app.api.deps import CurrentUser, SessionDep
from app.models.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, session: SessionDep):
    return await AuthService(session).register(body.email, body.password)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: SessionDep):
    token = await AuthService(session).login(body.email, body.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user
