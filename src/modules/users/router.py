from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.notifications.email_service import EmailService
from src.security.dependencies import get_email_service
from src.modules.users.service import UserService
from src.database.session import get_db
from src.modules.users.schemas import (
    UserRegistrationResponseSchema,
    UserRegistrationRequestSchema,
    MessageResponseSchema,
    UserActivationRequestSchema,
    UserLoginResponseSchema,
    UserLoginRequestSchema,
    TokenRefreshRequestSchema,
    TokenRefreshResponseSchema,
)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.post(
    "/register/",
    response_model=UserRegistrationResponseSchema,
    summary="User Registration",
    description=(
            "Register a new user with an email and password. "
            "The password is validated and stored in a hashed form. "
            "Every new user receives the USER role and an activation token."
    ),
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {
            "description": "User successfully registered.",
        },
        409: {
            "description": "Conflict - User with this email already exists.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "A user with this email already exists."
                    }
                }
            },
        },
        500: {
            "description": "Internal Server Error - An error occurred during user creation.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "An error occurred during user creation."
                    }
                }
            },
        },
    }
)
async def register_user(
        user_data: UserRegistrationRequestSchema,
        db: AsyncSession = Depends(get_db),
        email_service: EmailService = Depends(get_email_service),
) -> UserRegistrationResponseSchema:
    """
    Register a new user.
    Creates a new inactive user account with the default USER role.
    The password is validated and securely hashed before being stored.
    An activation token is generated for account activation.

    Args:
        user_data (UserRegistrationRequestSchema): The registration details including email and password.
        db (AsyncSession): The asynchronous database session.
        email_service (EmailService): The email service for sending emails.

    Returns:
        UserRegistrationResponseSchema: The newly created user's details.

    Raises:
        HTTPException:
            - 409 Conflict if a user with the same email exists.
            - 500 Internal Server Error if an error occurs during user creation.
    """

    service = UserService(db=db, email_service=email_service)
    try:
        return await service.register_user(user_data)

    except ValueError as exc:
        message = str(exc)

        if "already exists" in message:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=message,
            )

        if "Default user group" in message:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message,
        )


@router.post(
    "/activate/",
    response_model=MessageResponseSchema,
    summary="Activate user account",
    description="Activate a user account using a valid activation token.",
    status_code=status.HTTP_200_OK,
    responses={
        400: {
            "description": "Bad Request - The activation token is invalid or expired, "
            "or the user account is already active.",
            "content": {
                "application/json": {
                    "examples": {
                        "invalid_token": {
                            "summary": "Invalid Token",
                            "value": {
                                "detail": "Invalid or expired activation token."
                            },
                        },
                        "already_active": {
                            "summary": "Account Already Active",
                            "value": {
                                "detail": "User account is already active."
                            },
                        },
                    }
                }
            },
        },
    },
)
async def activate_user(
        activation_data: UserActivationRequestSchema,
        db: AsyncSession = Depends(get_db),
        email_service: EmailService = Depends(get_email_service),
) -> MessageResponseSchema:
    """
    Activate a user account.
    The endpoint validates the activation token, activates the user account,
    removes the activation token and returns a success message.

    Args:
        activation_data (UserActivationRequestSchema): Activation token request.
        db (AsyncSession): Database session.
        email_service (EmailService): The email service for sending emails.

    Raises:
        HTTPException:
            400 Bad Request:
                - Invalid or expired activation token.
                - User account is already activated.
    """

    service = UserService(db=db, email_service=email_service)

    try:
        return await service.activate_user(activation_data)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get(
    "/activate/",
    response_model=MessageResponseSchema,
    summary="Activate user account",
    description=(
        "Activate a user account using the activation token "
        "provided in the email link."
    ),
    status_code=status.HTTP_200_OK,
    responses={
        400: {
            "description": (
                "Bad Request - The activation token is invalid or expired, "
                "or the user account is already active."
            ),
            "content": {
                "application/json": {
                    "examples": {
                        "invalid_token": {
                            "summary": "Invalid Token",
                            "value": {
                                "detail": "Invalid or expired activation token."
                            },
                        },
                        "already_active": {
                            "summary": "Account Already Active",
                            "value": {
                                "detail": "User account is already active."
                            },
                        },
                    }
                }
            },
        },
    },
)
async def activate_user_by_link(
    token: str,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> MessageResponseSchema:
    """
    Activate a user account using an activation token from an email link.

    Args:
        token: Activation token received from the email link.
        db (AsyncSession): Database session.
        email_service (EmailService): The email service for sending emails.

    Returns:
        MessageResponseSchema: Confirmation of successful activation.

    Raises:
        HTTPException:
            400 Bad Request:
                - Invalid or expired activation token.
                - User account is already activated.
    """

    service = UserService(db=db, email_service=email_service)

    try:
        activation_data = UserActivationRequestSchema(token=token)

        return await service.activate_user(
            activation_data,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.post(
    "/login/",
    response_model=UserLoginResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="User Login",
    description="Authenticate a user and return access and refresh tokens.",
    responses={
        401: {
            "description": "Unauthorized - Invalid email or password.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Invalid email or password."
                    }
                }
            },
        },
        403: {
            "description": "Forbidden - User account is not activated.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User account is not activated."
                    }
                }
            },
        },
        500: {
            "description": "Internal Server Error - An error occurred while processing the request.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "An error occurred while processing the request."
                    }
                }
            },
        },
    },
)
async def login_user(
    user_data: UserLoginRequestSchema,
    db: AsyncSession = Depends(get_db),
) -> UserLoginResponseSchema:
    """
    Endpoint for user login.

    Authenticate a user using their email and password.
    If the credentials are valid and the account is activated, returns
    a pair of JWT tokens: an access token and a refresh token.

    Args:
        user_data (UserLoginRequestSchema): The user's login credentials.
        db (AsyncSession): The asynchronous database session.

    Returns:
        UserLoginResponseSchema: The generated access and refresh tokens.

    Raises:
        HTTPException:
            - 401 Unauthorized if the email or password is invalid.
            - 403 Forbidden if the user account is not activated.
            - 500 Internal Server Error if an unexpected error occurs.
    """

    service = UserService(db=db)

    try:
        return await service.login_user(user_data)

    except ValueError as exc:
        message = str(exc)

        if message == "Invalid email or password.":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=message,
            )

        if message == "User account is not activated.":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message,
        )


@router.post(
    "/refresh/",
    response_model=TokenRefreshResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Generate a new access token using a valid refresh token.",
    responses={
        401: {
            "description": "Unauthorized - Refresh token is invalid, expired or not found.",
            "content": {
                "application/json": {
                    "examples": {
                        "expired_jwt": {
                            "summary": "Expired JWT",
                            "value": {
                                "detail": "Token has expired."
                            },
                        },
                        "invalid_jwt": {
                            "summary": "Invalid JWT",
                            "value": {
                                "detail": "Invalid token."
                            },
                        },
                        "not_found": {
                            "summary": "Refresh token not found.",
                            "value": {
                                "detail": "Refresh token not found."
                            },
                        },
                        "invalid_refresh": {
                            "summary": "Invalid refresh token.",
                            "value": {
                                "detail": "Invalid refresh token."
                            },
                        },
                        "expired_refresh": {
                            "summary": "Expired refresh token.",
                            "value": {
                                "detail": "Refresh token has expired."
                            },
                        },
                    }
                }
            },
        },
        403: {
            "description": "User account is not activated.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "User account is not activated."
                    }
                }
            },
        },
        500: {
            "description": "Internal server error.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Unexpected server error."
                    }
                }
            }
        }
    },
)
async def refresh_access_token(
    refresh_data: TokenRefreshRequestSchema,
    db: AsyncSession = Depends(get_db),
) -> TokenRefreshResponseSchema:
    """
    Endpoint for refreshing an access token.

    The endpoint validates the provided refresh token, verifies that it
    exists in the database, checks that it has not expired, and ensures
    the associated user account is active.

    Args:
        refresh_data (TokenRefreshRequestSchema): Refresh token request.
        db (AsyncSession): Database session.

    Returns:
        TokenRefreshResponseSchema: Newly generated access token.

    Raises:
        HTTPException:
            - 401 Unauthorized if the refresh token is invalid, expired or not found.
            - 403 Forbidden if the user account is not activated.
            - 500 Internal Server Error for unexpected errors.
    """

    service = UserService(db=db)

    try:
        return await service.refresh_access_token(refresh_data)

    except ValueError as exc:
        message = str(exc)

        if message in (
            "Invalid token.",
            "Token has expired.",
            "Refresh token not found.",
            "Invalid refresh token.",
            "Refresh token has expired.",
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=message,
            )

        if message == "User account is not activated.":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message,
        )
