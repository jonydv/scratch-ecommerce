"""What the scheduler calls."""

from http import HTTPStatus

from fastapi import APIRouter, Depends

from app.dependencies import Db, require_task_caller
from app.integrations import cloud_tasks
from app.modules.returns import service

tasks_router = APIRouter(
    prefix=cloud_tasks.EVENT_PATH,
    dependencies=[Depends(require_task_caller)],
    include_in_schema=False,
)


@tasks_router.post("/pending-refunds", status_code=HTTPStatus.NO_CONTENT)
def settle_pending_refunds(db: Db) -> None:
    service.settle_pending(db)
