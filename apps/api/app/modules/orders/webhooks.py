"""What calls the API from outside: the payment provider and the scheduler."""

from http import HTTPStatus

from fastapi import APIRouter, Depends

from app.dependencies import Db, require_task_caller
from app.integrations import cloud_tasks
from app.modules.orders import service
from app.modules.orders.constants import WEBHOOK_PATH
from app.modules.payments.schemas import TaloNotice

# Anyone can call this one: it only makes the API ask Talo about a payment it already has.
talo_router = APIRouter(include_in_schema=False)


@talo_router.post(WEBHOOK_PATH, status_code=HTTPStatus.NO_CONTENT)
def talo_notice(body: TaloNotice, db: Db) -> None:
    service.notified(db, body.payment_id)


tasks_router = APIRouter(
    prefix=cloud_tasks.EVENT_PATH,
    dependencies=[Depends(require_task_caller)],
    include_in_schema=False,
)


@tasks_router.post("/order-expirations", status_code=HTTPStatus.NO_CONTENT)
def expire_orders(db: Db) -> None:
    service.expire_due(db)
