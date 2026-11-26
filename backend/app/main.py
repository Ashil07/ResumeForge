"""FastAPI application factory.

Run locally:  uv run uvicorn app.main:app --reload
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.runtime import compiled_graph
from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler
from app.core.logging import configure_logging
from app.core.request_log import RequestLogMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # One compiled LangGraph (+ checkpointer connection) for the whole process.
    async with compiled_graph() as graph:
        app.state.graph = graph
        yield


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition", "X-Request-ID"],
    )
    app.add_middleware(RequestLogMiddleware)  # outermost: sees every request, adds X-Request-ID
    app.add_exception_handler(AppError, app_error_handler)
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
