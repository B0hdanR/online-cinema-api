from fastapi import FastAPI

from src.core.config import settings

from src.modules.movies.router import router as movie_router
from src.modules.users.router import router as user_router
from src.modules.favorites.router import router as favorite_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="Backend API for Online Cinema",
)

app.include_router(movie_router)
app.include_router(user_router)
app.include_router(favorite_router)
