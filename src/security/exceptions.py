class BaseSecurityError(Exception):
    """Base class for security exceptions."""

    def __init__(self, message=None):
        if message is None:
            message = "A security error occurred."
        super().__init__(message)


class TokenExpiredError(BaseSecurityError):
    """Raised when JWT token has expired."""

    def __init__(self, message="Token has expired."):
        super().__init__(message)


class InvalidTokenError(BaseSecurityError):
    """Raised when JWT token is invalid."""

    def __init__(self, message="Invalid token."):
        super().__init__(message)
