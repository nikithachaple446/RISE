from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_env: Literal["development", "production"] = "development"
    secret_key: str = "development-only-not-for-production"
    access_token_expire_minutes: int = 60 * 24 * 7
    database_url: str = "sqlite:///./database/rise.db"
    cors_origins: str = (
        "http://127.0.0.1:8000,http://localhost:8000,"
        "http://127.0.0.1:5500,http://localhost:5500,"
        "http://127.0.0.1:8768,http://localhost:8768"
    )
    algorithm: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_settings(self) -> "Settings":
        if self.access_token_expire_minutes < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")
        if not self.database_url.strip():
            raise ValueError("DATABASE_URL must not be empty.")
        if "*" in self.cors_origin_list:
            raise ValueError("CORS_ORIGINS must list explicit origins.")
        if self.app_env == "production":
            placeholder_key = self.secret_key.lower()
            if (
                len(self.secret_key.encode("utf-8")) < 32
                or len(set(self.secret_key)) < 16
                or "replace-with" in placeholder_key
                or "development-only" in placeholder_key
            ):
                raise ValueError("Production SECRET_KEY must be at least 32 bytes.")
            if any(not origin.startswith("https://") for origin in self.cors_origin_list):
                raise ValueError("Production CORS_ORIGINS must contain only HTTPS origins.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
