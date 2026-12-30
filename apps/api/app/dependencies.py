"""What routes share: the database session and who is calling."""

from http import HTTPStatus
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError, ErrorCode
from app.integrations import cloud_tasks
from app.modules.auth import service as auth
from app.modules.auth import staff

SESSION_HEADER = "x-session-token"
CART_HEADER = "x-cart-token"
BEARER = "Bearer "

Db = Annotated[Session, Depends(get_db)]
SessionToken = Annotated[str, Header(alias=SESSION_HEADER)]


def current_session(db: Db, token: SessionToken = "") -> auth.CurrentSession:
    return auth.authenticate(db, token)


def current_staff(db: Db, token: SessionToken = "") -> staff.StaffSession:
    return staff.authenticate(db, token)


Current = Annotated[auth.CurrentSession, Depends(current_session)]
CurrentStaff = Annotated[staff.StaffSession, Depends(current_staff)]


def require_task_caller(authorization: Annotated[str, Header()] = "") -> None:
    """Cloud Tasks and Cloud Scheduler, with Google's signature."""
    token = authorization.removeprefix(BEARER) if authorization.startswith(BEARER) else ""
    if not cloud_tasks.is_task_caller(token):
        raise AppError(ErrorCode.UNAUTHORIZED, "Not allowed", HTTPStatus.UNAUTHORIZED)
