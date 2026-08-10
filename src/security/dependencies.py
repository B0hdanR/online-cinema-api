from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from src.notifications.email_service import EmailService
from src.database.session import get_db
from src.security.exceptions import TokenExpiredError, InvalidTokenError
from src.security.jwt import jwt_manager
from src.modules.users.models import UserModel
from src.modules.users.repository import UserRepository

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> UserModel:
    """
    Resolve the currently authenticated user from a Bearer access token.

    Raises:
        HTTPException:
            - 401 Unauthorized if the token is invalid, expired, or the user does not exist.
            - 403 Forbidden if the user account is not activated.
    """

    token = credentials.credentials

    try:
        payload = jwt_manager.decode_access_token(token)
    except (TokenExpiredError, InvalidTokenError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        )

    user_id = int(payload["sub"])

    repository = UserRepository(db)
    user = await repository.get_user_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is not activated.",
        )

    return user


def get_email_service() -> EmailService:
    return EmailService()
