import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

_EMAIL_HINT = "must look like name@example.com"


def _normalise_email(value: str) -> str:
    value = value.strip().lower()
    local, sep, domain = value.partition("@")
    if not sep or not local or "." not in domain or " " in value:
        raise ValueError(_EMAIL_HINT)
    return value


def _check_password_bytes(value: str) -> str:
    # bcrypt only uses the first 72 bytes; reject longer instead of silently truncating.
    if len(value.encode()) > 72:
        raise ValueError("must be at most 72 bytes")
    return value


Email = Annotated[str, Field(max_length=320), AfterValidator(_normalise_email)]
Password = Annotated[str, Field(min_length=8), AfterValidator(_check_password_bytes)]


class RegisterRequest(BaseModel):
    email: Email
    password: Password


class LoginRequest(BaseModel):
    email: Email
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    created_at: datetime


class DeleteAccountRequest(BaseModel):
    password: str
