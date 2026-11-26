import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import CareerProfileRow, ProfileItemRow


class ProfileRepository:
    """Every query is scoped by user_id: one user can never read another's evidence."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_personal(self, user_id: uuid.UUID) -> dict[str, Any]:
        row = await self.session.get(CareerProfileRow, user_id)
        return dict(row.personal) if row else {}

    async def set_personal(self, user_id: uuid.UUID, personal: dict[str, Any]) -> None:
        row = await self.session.get(CareerProfileRow, user_id)
        if row is None:
            self.session.add(CareerProfileRow(user_id=user_id, personal=personal))
        else:
            row.personal = personal
        await self.session.flush()

    async def list_items(self, user_id: uuid.UUID) -> list[ProfileItemRow]:
        result = await self.session.execute(
            select(ProfileItemRow)
            .where(ProfileItemRow.user_id == user_id)
            .order_by(ProfileItemRow.type, ProfileItemRow.position, ProfileItemRow.created_at)
        )
        return list(result.scalars())

    async def get_item(self, user_id: uuid.UUID, item_id: str) -> ProfileItemRow | None:
        result = await self.session.execute(
            select(ProfileItemRow).where(
                ProfileItemRow.user_id == user_id, ProfileItemRow.id == item_id
            )
        )
        return result.scalar_one_or_none()

    async def add_item(self, row: ProfileItemRow) -> ProfileItemRow:
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def save(self, row: ProfileItemRow) -> ProfileItemRow:
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def delete_item(self, user_id: uuid.UUID, item_id: str) -> bool:
        """Deletes the item; its bullets go with it via ON DELETE CASCADE."""
        result = await self.session.execute(
            delete(ProfileItemRow).where(
                ProfileItemRow.user_id == user_id, ProfileItemRow.id == item_id
            )
        )
        return (result.rowcount or 0) > 0
