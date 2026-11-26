"""Keep profile_items.embedding in sync with the item text.

Called by ProfileService after every create/update/import. If the embedding
backend is unavailable (e.g. model can't be downloaded offline) the rows keep
embedding = NULL and a warning is logged; `python -m app.rag.backfill` fills
them later. Saving a profile item never fails because of embeddings.
"""

import asyncio
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import ProfileItemRow
from app.rag.chunking import chunk_text
from app.rag.embeddings import get_embedder

log = logging.getLogger(__name__)


async def embed_items(session: AsyncSession, items: list[ProfileItemRow]) -> int:
    """Embed `items` (and the bullets of any parent among them). Returns rows embedded."""
    if not items:
        return 0
    rows = {r.id: r for r in items}

    # A parent's text is part of its bullets' chunks: re-embed those bullets too.
    parent_ids = [r.id for r in items if not r.type.endswith("_bullet")]
    if parent_ids:
        result = await session.execute(
            select(ProfileItemRow).where(ProfileItemRow.parent_id.in_(parent_ids))
        )
        rows.update({r.id: r for r in result.scalars()})

    needed_parents = {r.parent_id for r in rows.values() if r.parent_id} - set(rows)
    parents = dict(rows)
    if needed_parents:
        result = await session.execute(
            select(ProfileItemRow).where(ProfileItemRow.id.in_(needed_parents))
        )
        parents.update({r.id: r for r in result.scalars()})

    ordered = list(rows.values())
    texts = [chunk_text(r, parents.get(r.parent_id) if r.parent_id else None) for r in ordered]
    try:
        vectors = await asyncio.to_thread(get_embedder().embed, texts)
    except Exception:  # model download / runtime failure must not break saving
        log.warning(
            "Embedding failed for %d items; left NULL for backfill", len(ordered), exc_info=True
        )
        return 0
    for row, vec in zip(ordered, vectors, strict=True):
        row.embedding = vec
    await session.flush()
    return len(ordered)


async def embed_missing(session: AsyncSession, user_id: uuid.UUID | None = None) -> int:
    query = select(ProfileItemRow).where(ProfileItemRow.embedding.is_(None))
    if user_id is not None:
        query = query.where(ProfileItemRow.user_id == user_id)
    rows = list((await session.execute(query)).scalars())
    count = 0
    for i in range(0, len(rows), 64):
        count += await embed_items(session, rows[i : i + 64])
    return count
