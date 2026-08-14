from typing import Any
from urllib.parse import urlencode

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.security.exceptions import (
    MovieNotFoundError,
    FavoriteAlreadyExistsError,
    FavoriteCreateError,
    FavoriteNotFoundError,
    FavoriteDeleteError,
)
from src.modules.favorites.models import FavoriteModel
from src.modules.favorites.repository import FavoriteRepository
from src.modules.favorites.schemas import FavoriteListResponseSchema, FavoriteItemSchema
from src.modules.movies.repository import MovieRepository
from src.modules.movies.schemas import MovieOrdering
from src.modules.users.schemas import MessageResponseSchema


class FavoriteService:
    """
    Service for favorite business logic.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = FavoriteRepository(db)
        self.movie_repository = MovieRepository(db)

    async def add_favorite(
            self,
            user_id: int,
            movie_id: int
    ) -> MessageResponseSchema:
        """
        Add a movie to the user's favorites.
        """

        movie = await self.movie_repository.get_movie_by_id(movie_id)

        if not movie:
            raise MovieNotFoundError()

        existing = await self.repository.get_favorite(
            user_id=user_id,
            movie_id=movie_id,
        )

        if existing:
            raise FavoriteAlreadyExistsError()

        try:
            favorite = FavoriteModel(
                user_id=user_id,
                movie_id=movie_id
            )

            await self.repository.add_favorite(favorite)

        except SQLAlchemyError:
            await self.db.rollback()
            raise FavoriteCreateError()

        return MessageResponseSchema(message="Movie added to favorites.")

    async def remove_favorite(
            self,
            user_id: int,
            movie_id: int
    ) -> None:
        """
        Remove a movie from the user's favorites.
        """

        favorite = await self.repository.get_favorite(
            user_id=user_id,
            movie_id=movie_id
        )

        if not favorite:
            raise FavoriteNotFoundError()

        try:
            await self.repository.delete_favorite(favorite)

        except SQLAlchemyError:
            await self.db.rollback()
            raise FavoriteDeleteError()

    async def get_favorites(
        self,
        user_id: int,
        page: int,
        per_page: int,
        year: int | None = None,
        min_imdb: float | None = None,
        max_imdb: float | None = None,
        ordering: MovieOrdering = "id_desc",
        search: str | None = None,
    ) -> FavoriteListResponseSchema:
        """
        Return a paginated list of the user's favorite movies.
        """

        offset = (page - 1) * per_page

        total_items = await self.repository.get_favorites_count(
            user_id=user_id,
            year=year,
            min_imdb=min_imdb,
            max_imdb=max_imdb,
            search=search,
        )

        if total_items == 0:
            raise FavoriteNotFoundError("No favorite movies found.")

        favorites = await self.repository.get_favorites(
            user_id=user_id,
            offset=offset,
            limit=per_page,
            year=year,
            min_imdb=min_imdb,
            max_imdb=max_imdb,
            ordering=ordering,
            search=search,
        )

        if not favorites:
            raise FavoriteNotFoundError("No favorite movies found.")

        favorite_list = [
            FavoriteItemSchema.model_validate(favorite) for favorite in favorites
        ]

        total_pages = (total_items + per_page - 1) // per_page

        query_params: dict[str, Any] = {
            "per_page": per_page,
            "ordering": ordering,
        }

        if year is not None:
            query_params["year"] = year

        if min_imdb is not None:
            query_params["min_imdb"] = min_imdb

        if max_imdb is not None:
            query_params["max_imdb"] = max_imdb

        if search is not None:
            query_params["search"] = search

        prev_page = None
        if page > 1:
            prev_params = {"page": page - 1} | query_params
            prev_page = f"/favorites/?{urlencode(prev_params)}"

        next_page = None
        if page < total_pages:
            next_params = {"page": page + 1} | query_params
            next_page = f"/favorites/?{urlencode(next_params)}"

        return FavoriteListResponseSchema(
            items=favorite_list,
            prev_page=prev_page,
            next_page=next_page,
            total_pages=total_pages,
            total_items=total_items,
        )
