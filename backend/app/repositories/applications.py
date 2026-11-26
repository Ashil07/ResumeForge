import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import ApplicationRow, JDAnalysisCacheRow


class ApplicationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, row: ApplicationRow) -> ApplicationRow:
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def get(self, user_id: uuid.UUID, app_id: uuid.UUID) -> ApplicationRow | None:
        result = await self.session.execute(
            select(ApplicationRow).where(
                ApplicationRow.user_id == user_id, ApplicationRow.id == app_id
            )
        )
        return result.scalar_one_or_none()

    async def list(self, user_id: uuid.UUID) -> list[ApplicationRow]:
        result = await self.session.execute(
            select(ApplicationRow)
            .where(ApplicationRow.user_id == user_id)
            .order_by(ApplicationRow.created_at.desc())
        )
        return list(result.scalars())

    async def save(self, row: ApplicationRow) -> ApplicationRow:
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def delete(self, user_id: uuid.UUID, app_id: uuid.UUID) -> bool:
        result = await self.session.execute(
            delete(ApplicationRow).where(
                ApplicationRow.user_id == user_id, ApplicationRow.id == app_id
            )
        )
        return (result.rowcount or 0) > 0

    # --- JD analysis cache ---------------------------------------------

    async def cached_analysis(self, jd_hash: str) -> dict[str, Any] | None:
        row = await self.session.get(JDAnalysisCacheRow, jd_hash)
        return row.result if row else None

    async def cache_analysis(self, jd_hash: str, result: dict[str, Any]) -> None:
        stmt = insert(JDAnalysisCacheRow).values(jd_hash=jd_hash, result=result)
        await self.session.execute(
            stmt.on_conflict_do_update(index_elements=["jd_hash"], set_={"result": result})
        )
