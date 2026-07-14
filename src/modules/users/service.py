from datetime import datetime, timezone

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.users.models import (
    UserModel,
    ActivationTokenModel
)
from src.modules.users.repository import UserRepository
from src.modules.users.schemas import (
    UserRegistrationRequestSchema,
    UserRegistrationResponseSchema,
    UserActivationRequestSchema,
    MessageResponseSchema,
)


class UserService:
    """Service for user business logic."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = UserRepository(db)

    async def register_user(
            self,
            user_data: UserRegistrationRequestSchema,
    ) -> UserRegistrationResponseSchema:
        """Register a new user."""

        existing_user = await self.repository.get_user_by_email(str(user_data.email))

        if existing_user:
            raise ValueError(
                f"A user with this email {user_data.email} already exists.",
            )

        user_group = await self.repository.get_default_group()

        if not user_group:
            raise ValueError("Default user group not found.")

        try:
            new_user = UserModel(
                email=str(user_data.email),
                group_id=user_group.id,
            )
            new_user.password = user_data.password

            await self.repository.create_user(new_user)

            activation_token = ActivationTokenModel(
                user_id=new_user.id
            )

            await self.repository.create_activation_token(activation_token)
            await self.repository.save()
            await self.db.refresh(new_user)

        except SQLAlchemyError:
            await self.db.rollback()
            raise ValueError("An error occurred during user creation.")

        return UserRegistrationResponseSchema.model_validate(new_user)

    async def activate_user(
            self,
            activation_data: UserActivationRequestSchema,
    ) -> MessageResponseSchema:
        """
        Activate a user account using an activation token.
        """

        activation_token = await self.repository.get_activation_token(
            activation_data.token
        )

        if not activation_token:
            raise ValueError("Invalid or expired activation token.")

        if activation_token.expires_at < datetime.now(timezone.utc):
            await self.repository.delete_activation_token(activation_token)
            await self.repository.save()

            raise ValueError("Invalid or expired activation token.")

        user = activation_token.user

        if user.is_active:
            raise ValueError("User account is already activated.")

        user.is_active = True

        await self.repository.delete_activation_token(activation_token)
        await self.repository.save()

        return MessageResponseSchema(
            message="User account activated successfully."
        )
