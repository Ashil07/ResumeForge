"""Domain errors and the standard error response shape (docs/07-api.md).

Services raise AppError subclasses; they never import FastAPI. The handler
registered in main.py turns them into:
    {"error": {"code": "...", "message": "...", "details": {...}}}
"""

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"

    headers: dict[str, str] | None = None

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


class AuthError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ValidationFailed(AppError):
    status_code = 422
    code = "VALIDATION_FAILED"


class UnsupportedFileError(AppError):
    status_code = 415
    code = "UNSUPPORTED_FILE"


class ParseError(AppError):
    status_code = 422
    code = "PARSE_FAILED"


async def app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
        headers=exc.headers,
    )
