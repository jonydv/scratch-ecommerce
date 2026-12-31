"""Environment variables, validated once at startup."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import Field, HttpUrl, SecretStr, model_validator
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
    # The local mailbox.
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    email_from: str
    # Where the store is told about what needs attention. Empty sends nothing.
    store_notifications_email: str = ""
    # Uploaded photos, while they are kept on this computer.
    media_dir: Path = API_DIR / "media"
    # With a key, emails go through Resend instead of SMTP.
    resend_api_key: SecretStr = SecretStr("")
    # Without both, Google sign-in is not offered.
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")
    # Bank transfers. Without the four of them the store takes no orders.
    talo_api_base_url: str = ""
    talo_user_id: str = ""
    talo_client_id: str = ""
    talo_client_secret: SecretStr = SecretStr("")
    # Without a queue, background work runs inside this process.
    cloud_tasks_queue: str = ""
    tasks_caller_email: str = ""
    api_public_url: str = ""

    @model_validator(mode="after")
    def check_deployed_settings(self) -> Self:
        if self.app_env != AppEnv.LOCAL and not self.resend_api_key.get_secret_value():
            raise ValueError("RESEND_API_KEY is required outside local development")
        if self.cloud_tasks_queue and not (self.tasks_caller_email and self.api_public_url):
            raise ValueError("CLOUD_TASKS_QUEUE needs TASKS_CALLER_EMAIL and API_PUBLIC_URL")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
