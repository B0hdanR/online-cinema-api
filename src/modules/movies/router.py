from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_db
from src.modules.movies.schemas import (
    MovieCreateSchema,
    MovieUpdateSchema,
    MovieResponseSchema,
    MovieListResponseSchema,
    MovieOrdering,
)
from src.modules.movies.service import MovieService
from src.security.exceptions import (
    MovieAlreadyExistsError,
    MovieNotFoundError,
    MovieCreateError,
    MovieUpdateError,
    MovieDeleteError,
    CertificationNotFoundError,
    GenreNotFoundError,
    DirectorNotFoundError,
    StarNotFoundError,
)

router = APIRouter(
    prefix="/movies",
    tags=["Movies"],
)


@router.post(
    "/",
    response_model=MovieResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create a movie",
    description=(
        "Create a new movie in the database. "
        "The endpoint validates the provided certification, genres, directors "
        "and stars before creating the movie."
    ),
    responses={
        201: {
            "description": "Movie created successfully.",
        },
        404: {
            "description": "One or more related entities were not found.",
            "content": {
                "application/json": {
                    "examples": {
                        "certification": {
                            "summary": "Certification not found",
                            "value": {
                                "detail": "Certification not found."
                            }
                        },
                        "genre": {
                            "summary": "Genre not found",
                            "value": {
                                "detail": "One or more genres were not found."
                            }
                        },
                        "director": {
                            "summary": "Director not found",
                            "value": {
                                "detail": "One or more directors were not found."
                            }
                        },
                        "star": {
                            "summary": "Star not found",
                            "value": {
                                "detail": "One or more stars were not found."
                            }
                        },
                    }
                }
            },
        },
        409: {
            "description": "Movie already exists.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Movie already exists."
                    }
                }
            },
        },
        500: {
            "description": "Internal server error.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "An error occurred while creating the movie."
                    }
                }
            },
        },
    },
)
async def create_movie(
    movie_data: MovieCreateSchema,
    db: AsyncSession = Depends(get_db),
) -> MovieResponseSchema:
    """
    Create a new movie.

    This endpoint creates a new movie after validating: uniqueness, certification, genres, directors, stars.

    Args:
        movie_data (MovieCreateSchema): Movie creation payload.
        db (AsyncSession): Database session.

    Returns:
        MovieResponseSchema: Newly created movie.

    Raises:
        HTTPException:
            404 Not Found:
                Certification, genre, director or star was not found.

            409 Conflict:
                Movie already exists.

            500 Internal Server Error:
                Unexpected database error.
    """

    service = MovieService(db)

    try:
        return await service.create_movie(movie_data)

    except MovieAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except (
        CertificationNotFoundError,
        GenreNotFoundError,
        DirectorNotFoundError,
        StarNotFoundError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except MovieCreateError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=MovieListResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Get movie list",
    description=(
        "Retrieve a paginated list of movies. "
        "It is possible to filter movies by release year and IMDb rating, "
        "and sort them by price, year, IMDb score, votes, or default order."
    ),
    responses={
        404: {
            "description": "No movies found.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "No movies found."
                    }
                }
            },
        },
    },
)
async def get_movies(
    page: int = Query(1, ge=1, description="Page number (1-based index)"),
    per_page: int = Query(10, ge=1, le=20, description="Number of items per page"),
    year: int | None = Query(None, description="Filter by release year."),
    min_imdb: float | None = Query(None, ge=0, le=10, description="Minimum IMDb rating."),
    max_imdb: float | None = Query(None, ge=0, le=10, description="Maximum IMDb rating."),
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
    db: AsyncSession = Depends(get_db),
) -> MovieListResponseSchema:
    """
    Retrieve a paginated movie list.

    The endpoint returns a paginated collection of movies together
    with pagination metadata.

    Supports filtering and sorting.

    Args:
        page (int): Requested page number.
        per_page (int): Movies per page.
        year: Filter by release year.
        min_imdb: Minimum IMDb rating.
        max_imdb: Maximum IMDb rating.
        ordering: Sorting order.
        db (AsyncSession): Database session.

    Returns:
        MovieListResponseSchema: Paginated movie collection.

    Raises:
        HTTPException:
            404 Not Found:
                No movies were found.
    """

    service = MovieService(db)

    try:
        return await service.get_movies(
            page=page,
            per_page=per_page,
            year=year,
            min_imdb=min_imdb,
            max_imdb=max_imdb,
            ordering=ordering,
        )

    except MovieNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.get(
    "/{movie_id}/",
    response_model=MovieResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Get movie by ID",
    description=(
        "Retrieve detailed information about a movie using its unique identifier."
    ),
    responses={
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
    },
)
async def get_movie_by_id(
    movie_id: int,
    db: AsyncSession = Depends(get_db),
) -> MovieResponseSchema:
    """
    Retrieve a movie by its unique identifier.

    This endpoint returns detailed information about a movie.

    Args:
        movie_id (int): Movie identifier.
        db (AsyncSession): Database session.

    Returns:
        MovieResponseSchema: Movie details.

    Raises:
        HTTPException:
            404 Not Found:
                Movie was not found.
    """

    service = MovieService(db)

    try:
        return await service.get_movie_by_id(movie_id)

    except MovieNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.patch(
    "/{movie_id}/",
    response_model=MovieResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Update a movie",
    description=(
        "Update one or more movie fields. "
        "Only provided fields will be modified."
    ),
    responses={
        200: {
            "description": "Movie updated successfully.",
        },
        404: {
            "description": "Movie or related entity not found.",
            "content": {
                "application/json": {
                    "examples": {
                        "movie": {
                            "summary": "Movie not found",
                            "value": {
                                "detail": "Movie not found."
                            },
                        },
                        "certification": {
                            "summary": "Certification not found",
                            "value": {
                                "detail": "Certification not found."
                            },
                        },
                        "genre": {
                            "summary": "Genre not found",
                            "value": {
                                "detail": "One or more genres were not found."
                            },
                        },
                        "director": {
                            "summary": "Director not found",
                            "value": {
                                "detail": "One or more directors were not found."
                            },
                        },
                        "star": {
                            "summary": "Star not found",
                            "value": {
                                "detail": "One or more stars were not found."
                            },
                        },
                    }
                }
            },
        },
        409: {
            "description": "Movie already exists.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Movie already exists."
                    }
                }
            },
        },
        500: {
            "description": "Internal server error.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "An error occurred while updating the movie."
                    }
                }
            },
        },
    },
)
async def update_movie(
    movie_id: int,
    movie_data: MovieUpdateSchema,
    db: AsyncSession = Depends(get_db),
) -> MovieResponseSchema:
    """
    Update an existing movie.

    This endpoint updates only the provided movie fields.
    Related entities are validated before updating.

    Args:
        movie_id (int): Movie identifier.
        movie_data (MovieUpdateSchema): Updated movie data.
        db (AsyncSession): Database session.

    Returns:
        MovieResponseSchema: Updated movie.

    Raises:
        HTTPException:
            404 Not Found:
                Movie or related entity not found.

            409 Already Exists
                Movie already exists.

            500 Internal Server Error:
                Unexpected database error.
    """

    service = MovieService(db)

    try:
        return await service.update_movie(
            movie_id=movie_id,
            movie_data=movie_data,
        )

    except MovieAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except MovieNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except (
        CertificationNotFoundError,
        GenreNotFoundError,
        DirectorNotFoundError,
        StarNotFoundError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except MovieUpdateError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@router.delete(
    "/{movie_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a movie",
    description=(
        "Delete a movie using its unique identifier."
    ),
    responses={
        204: {
            "description": "Movie deleted successfully.",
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
        500: {
            "description": "Internal server error.",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "An error occurred while deleting the movie."
                    }
                }
            },
        },
    },
)
async def delete_movie(
    movie_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Delete a movie.

    This endpoint permanently removes a movie from the database.

    Args:
        movie_id (int): Movie identifier.
        db (AsyncSession): Database session.

    Raises:
        HTTPException:
            404 Not Found:
                Movie not found.

            500 Internal Server Error:
                Unexpected database error.
    """

    service = MovieService(db)

    try:
        await service.delete_movie(movie_id)

    except MovieNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    except MovieDeleteError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
