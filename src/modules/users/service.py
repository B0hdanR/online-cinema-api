from datetime import datetime, timezone

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.notifications.email_service import EmailService
from src.security.exceptions import TokenExpiredError, InvalidTokenError
from src.security.jwt import jwt_manager
from src.modules.users.models import (
    UserModel,
    ActivationTokenModel,
    RefreshTokenModel,
)
from src.modules.users.repository import UserRepository
from src.modules.users.schemas import (
    UserRegistrationRequestSchema,
    UserRegistrationResponseSchema,
    UserActivationRequestSchema,
    MessageResponseSchema,
    UserLoginRequestSchema,
    UserLoginResponseSchema,
    TokenRefreshRequestSchema,
    TokenRefreshResponseSchema,
)


class UserService:
    """Service for user business logic."""

    def __init__(
            self,
            db: AsyncSession,
            email_service: EmailService | None = None,
    ):
        self.db = db
        self.repository = UserRepository(db)
        self.email_service = email_service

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

            if self.email_service is None:
                raise RuntimeError("Email service is not configured.")

            await self.email_service.send_activation_email(
                to_email=new_user.email,
                activation_token=activation_token.token,
            )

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

    async def login_user(
            self,
            user_data: UserLoginRequestSchema
    ) -> UserLoginResponseSchema:
        """
        Authenticate a user and return JWT tokens.
        """

        user = await self.repository.get_user_by_email(
            str(user_data.email)
        )

        if not user or not user.verify_password(user_data.password):
            raise ValueError("Invalid email or password.")

        if not user.is_active:
            raise ValueError("User account is not activated.")

        access_jwt = jwt_manager.create_access_token(
            subject=str(user.id),
        )

        refresh_jwt = jwt_manager.create_refresh_token(
            subject=str(user.id),
        )

        refresh_token = RefreshTokenModel(
            user_id=user.id,
            token=refresh_jwt,
        )

        try:
            await self.repository.create_refresh_token(
                refresh_token,
            )

            await self.repository.save()

        except SQLAlchemyError:
            await self.db.rollback()
            raise ValueError(
                "An error occurred during login."
            )

        return UserLoginResponseSchema(
            access_token=access_jwt,
            refresh_token=refresh_jwt,
        )

    async def refresh_access_token(
        self,
        refresh_data: TokenRefreshRequestSchema,
    ) -> TokenRefreshResponseSchema:
        """
        Generate a new access token using a valid refresh token.
        """
        try:
            payload = jwt_manager.decode_refresh_token(
                refresh_data.refresh_token,
            )
        except (TokenExpiredError, InvalidTokenError) as exc:
            raise ValueError(str(exc))

        user_id = int(payload["sub"])

        refresh_token = await self.repository.get_refresh_token(
            refresh_data.refresh_token,
        )

        if not refresh_token:
            raise ValueError("Refresh token not found.")

        if refresh_token.user_id != user_id:
            raise ValueError("Invalid refresh token.")

        if refresh_token.expires_at < datetime.now(timezone.utc):
            await self.repository.delete_refresh_token(refresh_token)
            await self.repository.save()

            raise ValueError("Refresh token has expired.")

        if not refresh_token.user.is_active:
            raise ValueError("User account is not activated.")

        access_token = jwt_manager.create_access_token(
            subject=str(user_id),
        )

        return TokenRefreshResponseSchema(
            access_token=access_token,
        )
