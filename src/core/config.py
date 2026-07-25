from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Online Cinema API"
    PROJECT_VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    ENVIRONMENT: str = "development"

    SECRET_KEY: str = "dev_secret_key"

    DATABASE_URL: str = (
        "postgresql+asyncpg://user:password@localhost:5432/cinema_db"
    )

    JWT_ALGORITHM: str = "HS256"

    JWT_ACCESS_SECRET_KEY: str = "access_secret_key"
    JWT_REFRESH_SECRET_KEY: str = "refresh_secret_key"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

settings = Settings()
