"""Delete LangGraph checkpoint threads. Checkpoints hold a snapshot of the user's
profile, so they must go when the account or application they belong to goes."""

import uuid

from langgraph.graph.state import CompiledStateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import GenerationRunRow


async def run_ids(
    session: AsyncSession, user_id: uuid.UUID, application_id: uuid.UUID | None = None
) -> list[uuid.UUID]:
    q = select(GenerationRunRow.id).where(GenerationRunRow.user_id == user_id)
    if application_id is not None:
        q = q.where(GenerationRunRow.application_id == application_id)
    return list((await session.execute(q)).scalars())


async def delete_threads(graph: CompiledStateGraph, ids: list[uuid.UUID]) -> None:
    saver = graph.checkpointer
    if saver is None:
        return
    for i in ids:
        await saver.adelete_thread(str(i))
