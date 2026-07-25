from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError, ExpiredSignatureError

from src.core.config import settings
from src.security.exceptions import TokenExpiredError, InvalidTokenError


class JWTManager:
    """
    A manager for creating and decoding JWT access and refresh tokens.
    """

    def _create_token(
            self,
            subject: str,
            token_type: str,
            secret_key: str,
            expires_delta: timedelta
    ) -> str:
        """
        Create a JWT token.
        """

        now = datetime.now(timezone.utc)

        payload = {
            "sub": subject,
            "type": token_type,
            "iat": now,
            "exp": now + expires_delta,
        }

        return jwt.encode(payload, secret_key, algorithm=settings.JWT_ALGORITHM)

    def create_access_token(self, subject: str) -> str:
        """
        Create access token.
        """

        return self._create_token(
            subject=subject,
            token_type="access",
            secret_key=settings.JWT_ACCESS_SECRET_KEY,
            expires_delta=timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            ),
        )

    def create_refresh_token(self, subject: str) -> str:
        """
        Create refresh token.
        """

        return self._create_token(
            subject=subject,
            token_type="refresh",
            secret_key=settings.JWT_REFRESH_SECRET_KEY,
            expires_delta=timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            ),
        )

    def decode_access_token(self, token: str) -> dict:
        """
        Decode access token.
        """

        try:
            payload = jwt.decode(
                token,
                settings.JWT_ACCESS_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
        except ExpiredSignatureError as exc:
            raise TokenExpiredError from exc
        except JWTError as exc:
            raise InvalidTokenError from exc

        if payload.get("type") != "access":
            raise InvalidTokenError()

        return payload

    def decode_refresh_token(self, token: str) -> dict:
        """
        Decode refresh token.
        """

        try:
            payload = jwt.decode(
                token,
                settings.JWT_REFRESH_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
            )
        except ExpiredSignatureError as exc:
            raise TokenExpiredError from exc
        except JWTError as exc:
            raise InvalidTokenError from exc

        if payload.get("type") != "refresh":
            raise InvalidTokenError()

        return payload


jwt_manager = JWTManager()
