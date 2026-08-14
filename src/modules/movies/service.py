from typing import Any
from urllib.parse import urlencode

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.security.exceptions import (
    MovieAlreadyExistsError,
    CertificationNotFoundError,
    GenreNotFoundError,
    DirectorNotFoundError,
    StarNotFoundError,
    MovieCreateError,
    MovieNotFoundError,
    MovieUpdateError,
    MovieDeleteError,
)

from src.modules.movies.schemas import MovieOrdering
from src.modules.movies.models import MovieModel
from src.modules.movies.repository import MovieRepository
from src.modules.movies.schemas import (
    MovieCreateSchema,
    MovieResponseSchema,
    MovieListResponseSchema,
    MovieListItemSchema,
    MovieUpdateSchema,
)


class MovieService:
    """
    Service for movie business logic.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = MovieRepository(db)

    async def create_movie(
        self,
        movie_data: MovieCreateSchema,
    ) -> MovieResponseSchema:
        """
        Create a new movie.
        """

        existing_movie = await self.repository.get_movie_by_unique_fields(
            name=movie_data.name,
            year=movie_data.year,
            time=movie_data.time,
        )

        if existing_movie:
            raise MovieAlreadyExistsError(
                f"Movie '{movie_data.name}' already exists."
            )

        certification = await self.repository.get_certification_by_id(
            movie_data.certification_id,
        )

        if not certification:
            raise CertificationNotFoundError()

        genres = await self.repository.get_genres_by_ids(
            movie_data.genre_ids,
        )

        if len(genres) != len(movie_data.genre_ids):
            raise GenreNotFoundError()

        directors = await self.repository.get_directors_by_ids(
            movie_data.director_ids,
        )

        if len(directors) != len(movie_data.director_ids):
            raise DirectorNotFoundError()

        stars = await self.repository.get_stars_by_ids(
            movie_data.star_ids,
        )

        if len(stars) != len(movie_data.star_ids):
            raise StarNotFoundError()

        movie = MovieModel(
            name=movie_data.name,
            year=movie_data.year,
            time=movie_data.time,
            imdb=movie_data.imdb,
            votes=movie_data.votes,
            meta_score=movie_data.meta_score,
            gross=movie_data.gross,
            description=movie_data.description,
            price=movie_data.price,
            certification=certification,
            genres=genres,
            directors=directors,
            stars=stars,
        )

        try:
            movie = await self.repository.create_movie(movie)

        except SQLAlchemyError:
            await self.db.rollback()
            raise MovieCreateError()

        movie = await self.repository.get_movie_by_id(movie.id)

        return MovieResponseSchema.model_validate(movie)

    async def get_movies(
        self,
        page: int,
        per_page: int,
        year: int | None = None,
        min_imdb: float | None = None,
        max_imdb: float | None = None,
        ordering: MovieOrdering = "id_desc",
    ) -> MovieListResponseSchema:
        """
        Retrieve a paginated list of movies.
        """

        offset = (page - 1) * per_page

        total_items = await self.repository.get_movies_count(
            year=year,
            min_imdb=min_imdb,
            max_imdb=max_imdb,
        )

        if total_items == 0:
            raise MovieNotFoundError("No movies found.")

        movies = await self.repository.get_movies(
            offset=offset,
            limit=per_page,
            year=year,
            min_imdb=min_imdb,
            max_imdb=max_imdb,
            ordering=ordering,
        )

        if not movies:
            raise MovieNotFoundError("No movies found.")

        movie_list = [
            MovieListItemSchema.model_validate(movie)
            for movie in movies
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

        prev_page = None
        if page > 1:
            prev_params = {"page": page - 1} | query_params
            prev_page = f"/movies/?{urlencode(prev_params)}"

        next_page = None
        if page < total_pages:
            next_params = {"page": page + 1} | query_params
            next_page = f"/movies/?{urlencode(next_params)}"

        return MovieListResponseSchema(
            movies=movie_list,
            prev_page=prev_page,
            next_page=next_page,
            total_pages=total_pages,
            total_items=total_items,
        )

    async def get_movie_by_id(
        self,
        movie_id: int,
    ) -> MovieResponseSchema:
        """
        Retrieve a movie by its ID.
        """

        movie = await self.repository.get_movie_by_id(
            movie_id,
        )

        if not movie:
            raise MovieNotFoundError()

        return MovieResponseSchema.model_validate(movie)

    async def update_movie(
        self,
        movie_id: int,
        movie_data: MovieUpdateSchema,
    ) -> MovieResponseSchema:
        """
        Update an existing movie.
        """

        movie = await self.repository.get_movie_by_id(
            movie_id,
        )

        if not movie:
            raise MovieNotFoundError()

        update_data = movie_data.model_dump(exclude_unset=True)

        new_name = update_data.get("name", movie.name)
        new_year = update_data.get("year", movie.year)
        new_time = update_data.get("time", movie.time)

        existing_movie = await self.repository.get_movie_by_unique_fields_excluding_id(
            name=new_name,
            year=new_year,
            time=new_time,
            movie_id=movie.id,
        )

        if existing_movie:
            raise MovieAlreadyExistsError()

        if "certification_id" in update_data:
            certification_id = update_data.pop("certification_id")

            certification = await self.repository.get_certification_by_id(
                certification_id,
            )

            if not certification:
                raise CertificationNotFoundError()

            movie.certification = certification

        if "genre_ids" in update_data:
            genre_ids = update_data.pop("genre_ids")

            genres = await self.repository.get_genres_by_ids(
                genre_ids,
            )

            if len(genres) != len(genre_ids):
                raise GenreNotFoundError()

            movie.genres = genres

        if "director_ids" in update_data:
            director_ids = update_data.pop("director_ids")

            directors = await self.repository.get_directors_by_ids(
                director_ids,
            )

            if len(directors) != len(director_ids):
                raise DirectorNotFoundError()

            movie.directors = directors

        if "star_ids" in update_data:
            star_ids = update_data.pop("star_ids")

            stars = await self.repository.get_stars_by_ids(
                star_ids,
            )

            if len(stars) != len(star_ids):
                raise StarNotFoundError()

            movie.stars = stars

        for field, value in update_data.items():
            setattr(movie, field, value)

        try:
            movie = await self.repository.update_movie(
                movie,
            )

            movie = await self.repository.get_movie_by_id(
                movie.id,
            )

        except SQLAlchemyError:
            await self.db.rollback()
            raise MovieUpdateError()

        return MovieResponseSchema.model_validate(movie)

    async def delete_movie(
        self,
        movie_id: int,
    ) -> None:
        """
        Delete a movie.
        """

        movie = await self.repository.get_movie_by_id(
            movie_id,
        )

        if not movie:
            raise MovieNotFoundError()

        try:
            await self.repository.delete_movie(
                movie,
            )

        except SQLAlchemyError:
            await self.db.rollback()
            raise MovieDeleteError()
