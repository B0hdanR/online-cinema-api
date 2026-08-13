import csv
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.movies.models import (
    MovieModel,
    GenreModel,
    StarModel,
    DirectorModel,
    CertificationModel,
)

CSV_PATH = Path(__file__).parent / "seed_data" / "imdb_movies.csv"

# fields in the CSV that contain multiple values, separated by "|"
LIST_SEP = "|"


class MovieSeeder:
    """Seeds certifications, genres, directors, stars and movies from a CSV file."""

    def __init__(self, db: AsyncSession, csv_path: Path = CSV_PATH):
        self.db = db
        self.csv_path = csv_path

    async def seed(self) -> None:
        stmt = select(func.count(MovieModel.id))
        result = await self.db.execute(stmt)

        if result.scalar():
            print("  = movies already seeded, skipping")
            return

        try:
            with self.csv_path.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))

            for row in rows:
                certification = await self._get_or_create(
                    CertificationModel, row["certification"].strip()
                )
                genres = await self._get_or_create_many(
                    GenreModel, row["genres"].split(LIST_SEP)
                )
                directors = await self._get_or_create_many(
                    DirectorModel, row["directors"].split(LIST_SEP)
                )
                stars = await self._get_or_create_many(
                    StarModel, row["stars"].split(LIST_SEP)
                )

                movie = MovieModel(
                    name=row["name"].strip(),
                    year=int(row["year"]),
                    time=int(row["time"]),
                    imdb=float(row["imdb"]),
                    votes=int(row["votes"]),
                    meta_score=float(row["meta_score"]) if row.get("meta_score") else None,
                    gross=float(row["gross"]) if row.get("gross") else None,
                    description=row["description"].strip(),
                    price=Decimal(row["price"]),
                    certification=certification,
                    genres=genres,
                    directors=directors,
                    stars=stars,
                )
                self.db.add(movie)

            await self.db.commit()
            print(f"  + {len(rows)} movies added")

        except SQLAlchemyError as exc:
            await self.db.rollback()
            print(f"  ! database error while seeding movies: {exc}")
            raise
        except Exception as exc:
            await self.db.rollback()
            print(f"  ! unexpected error while seeding movies: {exc}")
            raise

    async def _get_or_create(self, model, name: str):
        name = name.strip()
        result = await self.db.execute(select(model).where(model.name == name))
        instance = result.scalar_one_or_none()

        if instance is None:
            instance = model(name=name)
            self.db.add(instance)
            await self.db.flush()

        return instance

    async def _get_or_create_many(self, model, names: list[str]):
        return [await self._get_or_create(model, name) for name in names if name.strip()]
