"""Called by Cloud Tasks and Cloud Scheduler, never by the web app."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header

from app.core.errors import AppError, ErrorCode
from app.integrations import cloud_tasks
from app.modules.audit import service

BEARER = "Bearer "


def require_task_caller(authorization: Annotated[str, Header()] = "") -> None:
    token = authorization.removeprefix(BEARER) if authorization.startswith(BEARER) else ""
    if not cloud_tasks.is_task_caller(token):
        raise AppError(ErrorCode.UNAUTHORIZED, "Not allowed", HTTPStatus.UNAUTHORIZED)


router = APIRouter(
    prefix=cloud_tasks.EVENT_PATH,
    dependencies=[Depends(require_task_caller)],
    include_in_schema=False,
)


@router.post("/retry", status_code=HTTPStatus.NO_CONTENT)
def retry_events() -> None:
    service.retry_pending()


@router.post("/{event_id}", status_code=HTTPStatus.NO_CONTENT)
def process_event(event_id: UUID) -> None:
    """An error answers 500, and Cloud Tasks tries again later."""
    service.process(event_id)
