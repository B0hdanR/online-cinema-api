from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.modules.users.models import (
    UserModel,
    UserGroupModel,
    UserGroupEnum,
    ActivationTokenModel,
    RefreshTokenModel,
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

    async def get_user_by_id(self, user_id: int) -> UserModel | None:
        """Return user by id if exists."""

        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_default_group(self) -> UserGroupModel | None:
        """Return default user group."""

        stmt = select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.USER)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def create_user(self, user: UserModel) -> UserModel:
        """Save a new user."""

        self.db.add(user)
        await self.db.flush()
        return user

    async def create_activation_token(
        self,
        activation_token: ActivationTokenModel,
    ) -> None:
        """Save a new activation token."""

        self.db.add(activation_token)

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

    async def create_refresh_token(
        self,
        refresh_token: RefreshTokenModel,
    ) -> None:
        """Save a new refresh token."""

        self.db.add(refresh_token)

    async def get_refresh_token(
            self,
            token: str,
    ) -> RefreshTokenModel | None:
        """Return refresh token if exists."""

        stmt = (
            select(RefreshTokenModel)
            .options(joinedload(RefreshTokenModel.user))
            .where(
                RefreshTokenModel.token == token,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def delete_refresh_token(
        self,
        refresh_token: RefreshTokenModel,
    ) -> None:
        """Delete refresh token."""

        await self.db.delete(refresh_token)

    async def save(self) -> None:
        """Commit current transaction."""

        await self.db.commit()
