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
)
async def create_movie(
    movie_data: MovieCreateSchema,
    db: AsyncSession = Depends(get_db),
) -> MovieResponseSchema:
    """
    Create a new movie.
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
)
async def get_movies(
    page: int = Query(1, ge=1, description="Page number (1-based index)"),
    per_page: int = Query(10, ge=1, le=20, description="Number of items per page"),
    db: AsyncSession = Depends(get_db),
) -> MovieListResponseSchema:
    """
    Retrieve paginated movies.
    """

    service = MovieService(db)

    try:
        return await service.get_movies(
            page=page,
            per_page=per_page,
        )

    except MovieNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.get(
    "/{movie_id}/",
    response_model=MovieResponseSchema,
)
async def get_movie_by_id(
    movie_id: int,
    db: AsyncSession = Depends(get_db),
) -> MovieResponseSchema:
    """
    Retrieve movie by ID.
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
)
async def update_movie(
    movie_id: int,
    movie_data: MovieUpdateSchema,
    db: AsyncSession = Depends(get_db),
) -> MovieResponseSchema:
    """
    Update movie.
    """

    service = MovieService(db)

    try:
        return await service.update_movie(
            movie_id=movie_id,
            movie_data=movie_data,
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
)
async def delete_movie(
    movie_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Delete movie.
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
