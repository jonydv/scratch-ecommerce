"""Where uploaded files are kept: a folder on this computer until there is an R2 account."""

from functools import lru_cache
from http import HTTPStatus
from pathlib import Path
from typing import Protocol

from app.core.errors import AppError, ErrorCode
from app.core.settings import AppEnv, get_settings


class Storage(Protocol):
    def save(self, key: str, content: bytes) -> None: ...

    def delete(self, key: str) -> None: ...


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self.root = root

    def path(self, key: str) -> Path:
        """Keys are built by the application, never taken from a request as they come."""
        return self.root / key

    def save(self, key: str, content: bytes) -> None:
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)


@lru_cache
def _local_storage(root: Path) -> LocalStorage:
    return LocalStorage(root)


def get_storage() -> LocalStorage:
    settings = get_settings()
    if settings.app_env != AppEnv.LOCAL:
        # The disk of a deployed container is lost on every restart.
        raise AppError(
            ErrorCode.STORAGE_UNAVAILABLE,
            "No file storage is configured",
            HTTPStatus.SERVICE_UNAVAILABLE,
        )
    return _local_storage(settings.media_dir)
