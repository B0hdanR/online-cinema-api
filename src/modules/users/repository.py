from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.users.models import (
    UserModel,
    UserGroupModel,
    UserGroupEnum
)


class UserRepository:
    """Repository for user database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_email(self, email: str) -> UserModel | None:
        """Return user by email if exists."""

        stmt = select(UserModel).where(UserModel.email == email)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_default_group(self) -> UserGroupModel | None:
        """Return default user group."""

        stmt = select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.USER)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def create_user(self, user: UserModel) -> UserModel:
        """Save user."""

        self.db.add(user)
        await self.db.flush()
        return user
