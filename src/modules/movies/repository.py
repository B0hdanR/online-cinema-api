from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.modules.movies.schemas import MovieOrdering
from src.modules.movies.models import (
    MovieModel,
    CertificationModel,
    GenreModel,
    DirectorModel,
    StarModel,
)


class MovieRepository:
    """
    Repository for movie database operations.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_movie(
        self,
        movie: MovieModel,
    ) -> MovieModel:
        """
        Create a new movie.
        """

        self.db.add(movie)
        await self.save()

        await self.db.refresh(movie)

        return movie

    async def get_movies(
            self,
            offset: int,
            limit: int,
            year: int | None = None,
            min_imdb: float | None = None,
            max_imdb: float | None = None,
            ordering: MovieOrdering = "id_desc",
    ) -> list[MovieModel]:
        stmt = select(MovieModel)

        if year is not None:
            stmt = stmt.where(MovieModel.year == year)

        if min_imdb is not None:
            stmt = stmt.where(MovieModel.imdb >= min_imdb)

        if max_imdb is not None:
            stmt = stmt.where(MovieModel.imdb <= max_imdb)

        if ordering == "price_asc":
            stmt = stmt.order_by(MovieModel.price.asc())

        elif ordering == "price_desc":
            stmt = stmt.order_by(MovieModel.price.desc())

        elif ordering == "year_asc":
            stmt = stmt.order_by(MovieModel.year.asc())

        elif ordering == "year_desc":
            stmt = stmt.order_by(MovieModel.year.desc())

        elif ordering == "imdb_asc":
            stmt = stmt.order_by(MovieModel.imdb.asc())

        elif ordering == "imdb_desc":
            stmt = stmt.order_by(MovieModel.imdb.desc())

        elif ordering == "votes_desc":
            stmt = stmt.order_by(MovieModel.votes.desc())

        else:
            stmt = stmt.order_by(MovieModel.id.desc())

        stmt = stmt.offset(offset).limit(limit)

        result = await self.db.execute(stmt)

        return list(result.scalars().all())

    async def get_movies_count(
        self,
        year: int | None = None,
        min_imdb: float | None = None,
        max_imdb: float | None = None,
    ) -> int:
        stmt = select(func.count(MovieModel.id))

        if year is not None:
            stmt = stmt.where(MovieModel.year == year)

        if min_imdb is not None:
            stmt = stmt.where(MovieModel.imdb >= min_imdb)

        if max_imdb is not None:
            stmt = stmt.where(MovieModel.imdb <= max_imdb)

        result = await self.db.execute(stmt)

        return result.scalar() or 0

    async def get_movie_by_id(
        self,
        movie_id: int,
    ) -> MovieModel | None:
        """
        Retrieve a movie by its ID.
        """

        stmt = (
            select(MovieModel)
            .options(
                joinedload(MovieModel.certification),
                joinedload(MovieModel.genres),
                joinedload(MovieModel.directors),
                joinedload(MovieModel.stars),
            )
            .where(MovieModel.id == movie_id)
        )

        result = await self.db.execute(stmt)

        return result.unique().scalar_one_or_none()

    async def get_movie_by_uuid(
        self,
        movie_uuid: UUID,
    ) -> MovieModel | None:
        """
        Retrieve a movie by its UUID.
        """

        stmt = (
            select(MovieModel)
            .where(
                MovieModel.uuid == movie_uuid
            )
        )

        result = await self.db.execute(stmt)

        return result.scalar_one_or_none()

    async def update_movie(
        self,
        movie: MovieModel,
    ) -> MovieModel:
        """
        Update an existing movie.
        """

        await self.save()
        await self.db.refresh(movie)

        return movie

    async def delete_movie(
        self,
        movie: MovieModel,
    ) -> None:
        """
        Delete a movie.
        """

        await self.db.delete(movie)
        await self.save()

    async def save(self) -> None:
        """
        Commit database changes.
        """

        await self.db.commit()

    async def get_movie_by_unique_fields(
        self,
        name: str,
        year: int,
        time: int,
    ) -> MovieModel | None:
        """
        Retrieve a movie by its unique fields.
        """

        stmt = select(MovieModel).where(
            MovieModel.name == name,
            MovieModel.year == year,
            MovieModel.time == time,
        )

        result = await self.db.execute(stmt)

        return result.scalar_one_or_none()

    async def get_movie_by_unique_fields_excluding_id(
        self,
        name: str,
        year: int,
        time: int,
        movie_id: int,
    ) -> MovieModel | None:
        """
        Retrieve a movie by its unique fields excluding itself.
        """

        stmt = select(MovieModel).where(
            MovieModel.name == name,
            MovieModel.year == year,
            MovieModel.time == time,
            MovieModel.id != movie_id,
        )

        result = await self.db.execute(stmt)

        return result.scalar_one_or_none()

    async def get_certification_by_id(
        self,
        certification_id: int,
    ) -> CertificationModel | None:
        """
        Retrieve a certification by its ID.
        """

        stmt = select(CertificationModel).where(
            CertificationModel.id == certification_id,
        )

        result = await self.db.execute(stmt)

        return result.scalar_one_or_none()

    async def get_genres_by_ids(
        self,
        genre_ids: list[int],
    ) -> list[GenreModel]:
        """
        Retrieve genres by their IDs.
        """

        stmt = select(GenreModel).where(
            GenreModel.id.in_(genre_ids),
        )

        result = await self.db.execute(stmt)

        return list(result.scalars().all())

    async def get_directors_by_ids(
        self,
        director_ids: list[int],
    ) -> list[DirectorModel]:
        """
        Retrieve directors by their IDs.
        """

        stmt = select(DirectorModel).where(
            DirectorModel.id.in_(director_ids),
        )

        result = await self.db.execute(stmt)

        return list(result.scalars().all())

    async def get_stars_by_ids(
        self,
        star_ids: list[int],
    ) -> list[StarModel]:
        """
        Retrieve stars by their IDs.
        """

        stmt = select(StarModel).where(
            StarModel.id.in_(star_ids),
        )

        result = await self.db.execute(stmt)

        return list(result.scalars().all())
