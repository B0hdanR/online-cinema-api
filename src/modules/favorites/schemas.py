from datetime import datetime

from pydantic import BaseModel

from src.modules.movies.schemas import MovieResponseSchema


class FavoriteItemSchema(BaseModel):
    added_at: datetime
    movies: MovieResponseSchema

    model_config = {
        "from_attributes": True
    }


class FavoriteListResponseSchema(BaseModel):
    items: list[FavoriteItemSchema]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int
