"""Environment variables, validated once at startup."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_SECRET_LENGTH = 32

API_DIR = Path(__file__).resolve().parents[2]
ENV_FILE_NAME = ".env"


def _env_files() -> tuple[Path, ...]:
    """The repository root file, then one next to the API. A container has neither."""
    directories = [*API_DIR.parents[1:2], API_DIR]
    return tuple(directory / ENV_FILE_NAME for directory in directories)


class AppEnv(StrEnum):
    LOCAL = "local"
    REVIEW = "review"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_env_files(), extra="ignore")

    app_env: AppEnv
    internal_api_token: SecretStr = Field(min_length=MIN_SECRET_LENGTH)
    session_secret: SecretStr = Field(min_length=MIN_SECRET_LENGTH)
    database_url: SecretStr
    site_url: HttpUrl
    smtp_host: str
    smtp_port: int
    email_from: str
    # With a key, emails go through Resend instead of SMTP.
    resend_api_key: SecretStr = SecretStr("")
    # Without both, Google sign-in is not offered.
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
