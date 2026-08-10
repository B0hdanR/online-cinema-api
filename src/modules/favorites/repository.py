from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.modules.favorites.models import FavoriteModel
from src.modules.movies.models import MovieModel
from src.modules.movies.schemas import MovieOrdering


class FavoriteRepository:
    """Repository for favorite database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_favorite(
        self,
        user_id: int,
        movie_id: int,
    ) -> FavoriteModel | None:
        """Return a favorite record if it exists."""

        stmt = select(FavoriteModel).where(
            FavoriteModel.user_id == user_id,
            FavoriteModel.movie_id == movie_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_favorite(self, favorite: FavoriteModel) -> FavoriteModel:
        """Save a new favorite record."""

        self.db.add(favorite)
        await self.save()
        await self.db.refresh(favorite)

        return favorite

    async def delete_favorite(self, favorite: FavoriteModel) -> None:
        """Delete a favorite record."""

        await self.db.delete(favorite)
        await self.save()

    async def get_favorites(
        self,
        user_id: int,
        offset: int,
        limit: int,
        year: int | None = None,
        min_imdb: float | None = None,
        max_imdb: float | None = None,
        ordering: MovieOrdering = "id_desc",
        search: str | None = None,
    ) -> list[FavoriteModel]:
        """Return a paginated, filtered, searched, and sorted list of the user's favorites."""

        stmt = (
            select(FavoriteModel)
            .join(MovieModel, MovieModel.id == FavoriteModel.movie_id)
            .options(
                joinedload(FavoriteModel.movies).joinedload(MovieModel.certification),
                joinedload(FavoriteModel.movies).selectinload(MovieModel.genres),
                joinedload(FavoriteModel.movies).selectinload(MovieModel.directors),
                joinedload(FavoriteModel.movies).selectinload(MovieModel.stars),
            )
            .where(FavoriteModel.user_id == user_id)
        )

        if year is not None:
            stmt = stmt.where(MovieModel.year == year)

        if min_imdb is not None:
            stmt = stmt.where(MovieModel.imdb >= min_imdb)

        if max_imdb is not None:
            stmt = stmt.where(MovieModel.imdb <= max_imdb)

        if search:
            stmt = stmt.where(MovieModel.name.ilike(f"%{search}%"))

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
            stmt = stmt.order_by(FavoriteModel.id.desc())

        stmt = stmt.offset(offset).limit(limit)

        result = await self.db.execute(stmt)

        return list(result.unique().scalars().all())

    async def get_favorites_count(
        self,
        user_id: int,
        year: int | None = None,
        min_imdb: float | None = None,
        max_imdb: float | None = None,
        search: str | None = None,
    ) -> int:
        """Return the count of the user's favorites matching the filters."""

        stmt = (
            select(func.count(FavoriteModel.id))
            .join(MovieModel, MovieModel.id == FavoriteModel.movie_id)
            .where(FavoriteModel.user_id == user_id)
        )

        if year is not None:
            stmt = stmt.where(MovieModel.year == year)

        if min_imdb is not None:
            stmt = stmt.where(MovieModel.imdb >= min_imdb)

        if max_imdb is not None:
            stmt = stmt.where(MovieModel.imdb <= max_imdb)

        if search:
            stmt = stmt.where(MovieModel.name.ilike(f"%{search}%"))

        result = await self.db.execute(stmt)

        return result.scalar() or 0

    async def save(self) -> None:
        """Commit current transaction."""

        await self.db.commit()
