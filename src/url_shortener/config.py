"""Application configuration, loaded from environment variables and a .env file."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DB = Path.home() / ".url-shortener" / "urls.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="URLSHORT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # SQLAlchemy database URL. Defaults to a SQLite file in the home directory.
    database_url: str = f"sqlite:///{DEFAULT_DB.as_posix()}"

    # Base URL used when displaying full short links (no trailing slash).
    base_url: str = "http://localhost:8000"

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.base_url = self.base_url.rstrip("/")


def get_settings() -> Settings:
    """Return a fresh Settings instance (re-reads env each call)."""
    return Settings()
