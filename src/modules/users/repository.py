from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.modules.users.models import (
    UserModel,
    UserGroupModel,
    UserGroupEnum,
    ActivationTokenModel,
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

    async def get_activation_token(
            self,
            token: str,
    ) -> ActivationTokenModel | None:
        """Return activation token if exists."""

        stmt = (
            select(ActivationTokenModel)
            .options(joinedload(ActivationTokenModel.user))
            .where(
                ActivationTokenModel.token == token,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def delete_activation_token(
        self,
        activation_token: ActivationTokenModel,
    ) -> None:
        """Delete activation token."""

        await self.db.delete(activation_token)
