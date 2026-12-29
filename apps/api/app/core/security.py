"""Credential that proves a request comes from Next.js or Cloud Tasks."""

from http import HTTPStatus
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AppError, ErrorCode
from app.core.settings import Settings, get_settings

_bearer = HTTPBearer(auto_error=False)


def require_internal_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    expected = settings.internal_api_token.get_secret_value().encode()
    received = credentials.credentials.encode() if credentials else b""
    if not compare_digest(received, expected):
        raise AppError(
            ErrorCode.UNAUTHORIZED, "Missing or invalid credential", HTTPStatus.UNAUTHORIZED
        )
