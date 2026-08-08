from fastapi import APIRouter, status, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.security.exceptions import (
    MovieNotFoundError,
    FavoriteAlreadyExistsError,
    FavoriteCreateError,
    FavoriteNotFoundError,
    FavoriteDeleteError,
)
from src.database.session import get_db
from src.security.dependencies import get_current_user
from src.modules.users.models import UserModel
from src.modules.users.schemas import MessageResponseSchema
from src.modules.favorites.service import FavoriteService
from src.modules.favorites.schemas import FavoriteListResponseSchema
from src.modules.movies.schemas import MovieOrdering

router = APIRouter(
    prefix="/favorites",
    tags=["Favorites"],
)


@router.post(
    "/{movie_id}/",
    response_model=MessageResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Add movie to favorites",
    description=(
        "Add a movie to the current user's favorites list. "
        "The movie must exist and must not already be present in the "
        "user's favorites."
    ),
    responses={
        201: {
            "description": "Movie successfully added to favorites.",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Movie added to favorites."
                    }
                }
            },
        },
        404: {
            "description": "Movie not found.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Movie not found."
                    }
                }
            },
        },
        409: {
            "description": "Movie is already in favorites.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Movie is already in favorites."
                    }
                }
            },
        },
        500: {
            "description": "Failed to add movie to favorites.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Failed to add movie to favorites."
                    }
                }
            },
        },
    },
)
async def add_to_favorites(
    movie_id: int,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponseSchema:
    """
    Add a movie to the authenticated user's favorites.

    Args:
        movie_id (int): ID of the movie to add.
        current_user (UserModel): The authenticated user.
        db (AsyncSession): Database session.

    Returns:
        MessageResponseSchema: Confirmation message.

    Raises:
        HTTPException:
            - 404 Not Found if the movie does not exist.
            - 409 Conflict if the movie is already in favorites.
            - 500 Internal Server Error if the movie cannot be added to favorites.
    """

    service = FavoriteService(db)

    try:
        return await service.add_favorite(
            user_id=current_user.id,
            movie_id=movie_id,
        )

    except MovieNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except FavoriteAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except FavoriteCreateError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@router.delete(
    "/{movie_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove movie from favorites",
    description="Remove a movie from the current user's favorites list.",
    responses={
        404: {
            "description": "Movie not found in favorites.",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie not found in favorites."}
                }
            },
        },
        500: {
            "description": "Failed to remove movie from favorites.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Failed to remove movie from favorites."
                    }
                }
            },
        },
    },
)
async def remove_from_favorites(
    movie_id: int,
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Remove a movie from the authenticated user's favorites.

    Args:
        movie_id (int): ID of the movie to remove.
        current_user (UserModel): The authenticated user.
        db (AsyncSession): Database session.

    Raises:
        HTTPException:
            - 404 Not Found if the movie is not in favorites.
            - 500 Internal Server Error if the movie cannot be removed from favorites.
    """

    service = FavoriteService(db)

    try:
        return await service.remove_favorite(
            user_id=current_user.id,
            movie_id=movie_id,
        )

    except FavoriteNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except FavoriteDeleteError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=FavoriteListResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Get favorite movies",
    description=(
        "Retrieve a paginated list of the current user's favorite movies. "
        "This endpoint supports pagination, searching, filtering and sorting"
    ),
    responses={
        404: {
            "description": "No favorite movies found.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "No favorite movies found."
                    }
                }
            },
        },
    },
)
async def get_favorites(
    page: int = Query(1, ge=1, description="Page number (1-based index)"),
    per_page: int = Query(10, ge=1, le=20, description="Number of items per page"),
    year: int | None = Query(None, description="Filter by release year."),
    min_imdb: float | None = Query(None, ge=0, le=10, description="Minimum IMDb rating."),
    max_imdb: float | None = Query(None, ge=0, le=10, description="Maximum IMDb rating."),
    search: str | None = Query(None, min_length=1, description="Search by movie title."),
    ordering: MovieOrdering = Query(
        default="id_desc",
        description=(
            "Sorting:\n"
            "- id_desc\n"
            "- price_asc\n"
            "- price_desc\n"
            "- year_asc\n"
            "- year_desc\n"
            "- imdb_asc\n"
            "- imdb_desc\n"
            "- votes_desc"
        ),
    ),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FavoriteListResponseSchema:
    """
    Retrieve the authenticated user's favorite movies.

    Args:
        page (int): Requested page number.
        per_page (int): Movies per page.
        year: Filter by release year.
        min_imdb: Minimum IMDb rating.
        max_imdb: Maximum IMDb rating.
        search: Search by movie title.
        ordering: Sorting order.
        current_user (UserModel): The authenticated user.
        db (AsyncSession): Database session.

    Returns:
        FavoriteListResponseSchema: Paginated favorite movies.

    Raises:
        HTTPException:
            - 404 Not Found if no favorite movies match the request.
    """

    service = FavoriteService(db)

    try:
        return await service.get_favorites(
            user_id=current_user.id,
            page=page,
            per_page=per_page,
            year=year,
            min_imdb=min_imdb,
            max_imdb=max_imdb,
            search=search,
            ordering=ordering,
        )

    except FavoriteNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
