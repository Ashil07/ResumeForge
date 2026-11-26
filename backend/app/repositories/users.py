import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import CareerProfileRow, UserRow


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, user_id: uuid.UUID) -> UserRow | None:
        return await self.session.get(UserRow, user_id)

    async def get_by_email(self, email: str) -> UserRow | None:
        result = await self.session.execute(select(UserRow).where(UserRow.email == email))
        return result.scalar_one_or_none()

    async def create(self, email: str, password_hash: str) -> UserRow:
        user = UserRow(email=email, password_hash=password_hash)
        self.session.add(user)
        await self.session.flush()
        # Every user gets an (empty) career profile up front.
        self.session.add(CareerProfileRow(user_id=user.id, personal={"email": email}))
        await self.session.flush()
        return user
