import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AuthError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.tables import UserRow
from app.repositories.users import UserRepository

# Used to keep login timing similar whether or not the email exists.
_DUMMY_HASH = hash_password("timing-equaliser")


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.users = UserRepository(session)

    async def register(self, email: str, password: str) -> UserRow:
        if await self.users.get_by_email(email):
            raise ConflictError("An account with this email already exists")
        user = await self.users.create(email, hash_password(password))
        await self.session.commit()
        return user

    async def login(self, email: str, password: str) -> str:
        user = await self.users.get_by_email(email)
        if user is None:
            verify_password(password, _DUMMY_HASH)
            raise AuthError("Invalid email or password")
        if not verify_password(password, user.password_hash):
            raise AuthError("Invalid email or password")
        return create_access_token(str(user.id))

    async def get_user(self, user_id: uuid.UUID) -> UserRow | None:
        return await self.users.get(user_id)

    async def delete_account(self, user: UserRow, password: str) -> None:
        """Deletes the user and, by ON DELETE CASCADE, their profile, embeddings,
        applications, runs, versions and exported files."""
        if not verify_password(password, user.password_hash):
            raise AuthError("Password is incorrect")
        await self.session.delete(user)
        await self.session.commit()
