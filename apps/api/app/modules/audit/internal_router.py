"""Called by Cloud Tasks and Cloud Scheduler, never by the web app."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import require_task_caller
from app.integrations import cloud_tasks
from app.modules.audit import service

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
