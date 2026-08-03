from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator
from uuid import UUID

MovieOrdering = Literal[
    "id_desc",
    "price_asc",
    "price_desc",
    "year_asc",
    "year_desc",
    "imdb_asc",
    "imdb_desc",
    "votes_desc",
]


class GenreSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True
    }


class DirectorSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True
    }


class StarSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True
    }


class CertificationSchema(BaseModel):
    id: int
    name: str

    model_config = {
        "from_attributes": True
    }


class MovieBaseSchema(BaseModel):
    name: str = Field(max_length=255)
    year: int = Field(ge=1888)
    time: int = Field(gt=0)
    imdb: float = Field(ge=0, le=10)
    votes: int = Field(ge=0)
    meta_score: float | None = Field(default=None, ge=0, le=100)
    gross: float | None = Field(default=None, ge=0)
    description: str
    price: Decimal = Field(ge=0)
    certification_id: int

    model_config = {
        "from_attributes": True
    }

    @field_validator("year")
    @classmethod
    def validate_year(cls, value: int) -> int:
        current_year = datetime.now().year

        if value > current_year + 1:
            raise ValueError(
                f"Year cannot be greater than {current_year + 1}."
            )

        return value


class MovieCreateSchema(MovieBaseSchema):
    genre_ids: list[int]
    director_ids: list[int]
    star_ids: list[int]


class MovieUpdateSchema(BaseModel):
    name: str | None = None
    year: int | None = None
    time: int | None = None
    imdb: float | None = Field(default=None, ge=0, le=10)
    votes: int | None = Field(default=None, ge=0)
    meta_score: float | None = Field(default=None, ge=0, le=100)
    gross: float | None = Field(default=None, ge=0)
    description: str | None = None
    price: Decimal | None = Field(default=None, ge=0)
    certification_id: int | None = None
    genre_ids: list[int] | None = None
    director_ids: list[int] | None = None
    star_ids: list[int] | None = None

    model_config = {
        "from_attributes": True
    }

    @field_validator("year")
    @classmethod
    def validate_year(cls, value: int | None) -> int | None:
        if value is None:
            return value

        current_year = datetime.now().year

        if value > current_year + 1:
            raise ValueError(f"Year cannot be greater than {current_year + 1}.")

        return value


class MovieResponseSchema(MovieBaseSchema):
    id: int
    uuid: UUID
    certification: CertificationSchema
    genres: list[GenreSchema]
    directors: list[DirectorSchema]
    stars: list[StarSchema]

    model_config = {
        "from_attributes": True
    }


class MovieListItemSchema(BaseModel):
    id: int
    uuid: UUID
    name: str
    year: int
    imdb: float
    price: Decimal

    model_config = {
        "from_attributes": True
    }


class MovieListResponseSchema(BaseModel):
    movies: list[MovieListItemSchema]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int

    model_config = {
        "from_attributes": True
    }
