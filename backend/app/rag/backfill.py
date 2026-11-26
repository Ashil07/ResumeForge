"""Embed every profile item that has no embedding yet.

uv run python -m app.rag.backfill
"""

import asyncio

from app.db.session import SessionLocal
from app.rag.indexer import embed_missing


async def main() -> None:
    async with SessionLocal() as session:
        n = await embed_missing(session)
        await session.commit()
    print(f"Embedded {n} profile items")


if __name__ == "__main__":
    asyncio.run(main())
