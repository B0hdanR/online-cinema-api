from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    Float,
    Text,
    DECIMAL,
    ForeignKey,
    Table,
    Column,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


movie_genres = Table(
    "movie_genres",
    Base.metadata,
    Column(
        "movie_id",
        ForeignKey("movies.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "genre_id",
        ForeignKey("genres.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

movie_directors = Table(
    "movie_directors",
    Base.metadata,
    Column(
        "movie_id",
        ForeignKey("movies.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "director_id",
        ForeignKey("directors.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

movie_stars = Table(
    "movie_stars",
    Base.metadata,
    Column(
        "movie_id",
        ForeignKey("movies.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "star_id",
        ForeignKey("stars.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class GenreModel(Base):
    """Movie genre."""

    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        secondary=movie_genres,
        back_populates="genres",
    )

    def __repr__(self):
        return f"<Genre(name='{self.name}')>"


class StarModel(Base):
    """Movie actor."""

    __tablename__ = "stars"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        secondary=movie_stars,
        back_populates="stars",
    )

    def __repr__(self):
        return f"<Star(name='{self.name}')>"


class DirectorModel(Base):
    """Movie director."""

    __tablename__ = "directors"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        secondary=movie_directors,
        back_populates="directors",
    )

    def __repr__(self):
        return f"<Director(name='{self.name}')>"


class CertificationModel(Base):
    """Movie certification."""

    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    movies: Mapped[list["MovieModel"]] = relationship(
        "MovieModel",
        back_populates="certification",
    )

    def __repr__(self):
        return f"<Certification(name='{self.name}')>"


class MovieModel(Base):
    """Movie."""

    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    uuid: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        default=uuid4,
        unique=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    time: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    imdb: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    votes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    meta_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    gross: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    price: Mapped[Decimal] = mapped_column(
        DECIMAL(10, 2),
        nullable=False,
    )

    certification_id: Mapped[int] = mapped_column(
        ForeignKey("certifications.id", ondelete="RESTRICT"),
        nullable=False,
    )

    certification: Mapped["CertificationModel"] = relationship(
        back_populates="movies",
    )

    genres: Mapped[list["GenreModel"]] = relationship(
        secondary=movie_genres,
        back_populates="movies",
    )

    directors: Mapped[list["DirectorModel"]] = relationship(
        secondary=movie_directors,
        back_populates="movies",
    )

    stars: Mapped[list["StarModel"]] = relationship(
        secondary=movie_stars,
        back_populates="movies",
    )

    __table_args__ = (
        UniqueConstraint(
            "name",
            "year",
            "time",
            name="unique_movie_name_year_time",
        ),
    )

    def __repr__(self):
        return f"<Movie(name='{self.name}', year='{self.year}')>"
