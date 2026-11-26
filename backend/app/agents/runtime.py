"""Compile the graph once per process with a durable checkpointer.

Postgres checkpoints mean a run paused on a gap question or for review can be
resumed hours later, even after a restart.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from app.agents.graph import build_graph
from app.core.config import get_settings


def psycopg_url(database_url: str) -> str:
    """The app uses asyncpg (`postgresql+asyncpg://...?ssl=require`); the LangGraph
    checkpointer uses psycopg, which wants `postgresql://...?sslmode=require`."""
    url = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url.replace("?ssl=", "?sslmode=").replace("&ssl=", "&sslmode=")


@asynccontextmanager
async def compiled_graph() -> AsyncIterator[CompiledStateGraph]:
    s = get_settings()
    if s.checkpointer == "memory":
        yield build_graph().compile(checkpointer=InMemorySaver())
        return
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    conn = psycopg_url(s.database_url)
    async with AsyncPostgresSaver.from_conn_string(conn) as saver:
        await saver.setup()  # idempotent: creates checkpoint tables on first run
        yield build_graph().compile(checkpointer=saver)
