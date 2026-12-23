"""Application settings, read from environment variables and an optional .env file.

Every variable is prefixed with ``AUTOML_``; see ``backend/.env.example``.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


def _upper(value: object) -> object:
    return value.upper() if isinstance(value, str) else value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AUTOML_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AutoML Ops"
    environment: Literal["local", "test", "production"] = "local"

    log_level: Annotated[LogLevel, BeforeValidator(_upper)] = "INFO"
    # "json" for machines (default, used in production), "console" for humans.
    log_format: Literal["json", "console"] = "json"

    # Origins allowed to call the API from a browser (the Next.js frontend).
    cors_origins: list[str] = ["http://localhost:3000"]

    # SQLAlchemy URL. Left out of repr() because it can contain a password.
    database_url: str = Field(
        default="postgresql+psycopg://localhost:5432/automl",
        repr=False,
    )


@lru_cache
def get_settings() -> Settings:
    """Settings for the running process, loaded once."""
    return Settings()
