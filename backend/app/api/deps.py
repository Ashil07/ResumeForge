import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ratelimit
from app.core.errors import AuthError
from app.core.security import decode_access_token
from app.db.session import get_session
from app.db.tables import UserRow
from app.services.auth import AuthService

SessionDep = Annotated[AsyncSession, Depends(get_session)]

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    session: SessionDep,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> UserRow:
    if creds is None:
        raise AuthError("Missing bearer token")
    sub = decode_access_token(creds.credentials)
    if sub is None:
        raise AuthError("Invalid or expired token")
    try:
        user_id = uuid.UUID(sub)
    except ValueError as exc:
        raise AuthError("Invalid token subject") from exc
    user = await AuthService(session).get_user(user_id)
    if user is None:
        raise AuthError("User no longer exists")
    return user


CurrentUser = Annotated[UserRow, Depends(get_current_user)]


def rate_limited(name: str):
    """Route dependency: count one hit against LIMITS[name] for the current user."""

    async def dependency(user: CurrentUser) -> None:
        ratelimit.check(name, str(user.id))

    return Depends(dependency)
