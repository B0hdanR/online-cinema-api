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


class BaseMovieError(Exception):
    """Base class for movie exceptions."""

    def __init__(self, message: str | None = None):
        if message is None:
            message = "A movie error occurred."
        super().__init__(message)


class MovieAlreadyExistsError(BaseMovieError):
    """Raised when a movie already exists."""

    def __init__(self, message="Movie already exists."):
        super().__init__(message)


class MovieNotFoundError(BaseMovieError):
    """Raised when a movie is not found."""

    def __init__(self, message="Movie not found."):
        super().__init__(message)


class CertificationNotFoundError(BaseMovieError):
    """Raised when certification is not found."""

    def __init__(self, message="Certification not found."):
        super().__init__(message)


class GenreNotFoundError(BaseMovieError):
    """Raised when one or more genres are not found."""

    def __init__(self, message="One or more genres were not found."):
        super().__init__(message)


class DirectorNotFoundError(BaseMovieError):
    """Raised when one or more directors are not found."""

    def __init__(self, message="One or more directors were not found."):
        super().__init__(message)


class StarNotFoundError(BaseMovieError):
    """Raised when one or more stars are not found."""

    def __init__(self, message="One or more stars were not found."):
        super().__init__(message)


class MovieCreateError(BaseMovieError):
    """Raised when movie creation fails."""

    def __init__(self, message="An error occurred while creating the movie."):
        super().__init__(message)


class MovieUpdateError(BaseMovieError):
    """Raised when movie update fails."""

    def __init__(self, message="An error occurred while updating the movie."):
        super().__init__(message)


class MovieDeleteError(BaseMovieError):
    """Raised when movie delete fails."""

    def __init__(self, message="An error occurred while deleting the movie."):
        super().__init__(message)


class BaseFavoriteError(Exception):
    """Base class for favorite exceptions."""

    def __init__(self, message: str | None = None):
        if message is None:
            message = "A favorite error occurred."
        super().__init__(message)


class FavoriteAlreadyExistsError(BaseFavoriteError):
    """Raised when a movie is already in the user's favorites."""

    def __init__(self, message="Movie is already in favorites."):
        super().__init__(message)


class FavoriteNotFoundError(BaseFavoriteError):
    """Raised when a favorite record is not found."""

    def __init__(self, message="Movie not found in favorites."):
        super().__init__(message)


class FavoriteCreateError(BaseFavoriteError):
    """Raised when a favorite cannot be created."""

    def __init__(self, message="Failed to add movie to favorites."):
        super().__init__(message)


class FavoriteDeleteError(BaseFavoriteError):
    """Raised when a favorite cannot be removed."""

    def __init__(self, message="Failed to remove movie from favorites."):
        super().__init__(message)


class EmailSendError(Exception):
    """Raised when an email cannot be sent."""

    def __init__(self, message: str | None = None):
        if message is None:
            message = "An error occurred while sending the email."
        super().__init__(message)
