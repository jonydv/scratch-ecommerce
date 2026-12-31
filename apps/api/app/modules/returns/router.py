"""HTTP for the botón de arrepentimiento and the returns it opens."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header

from app.dependencies import CurrentStaff, Db
from app.modules.returns import service
from app.modules.returns.schemas import (
    InspectionIn,
    NoteIn,
    OrderReturnOut,
    ReturnFromLinkIn,
    ReturnIn,
    ReturnOut,
    StaffReturnOut,
)

# The same header as the order it belongs to.
ORDER_HEADER = "x-order-token"
STEP = "/staff/returns/{return_id}"

router = APIRouter(tags=["returns"])

Token = Annotated[str, Header(alias=ORDER_HEADER)]


@router.post("/store/returns", status_code=HTTPStatus.CREATED)
def request_return(body: ReturnIn, db: Db) -> ReturnOut:
    return service.request_with_email(db, body.order_number, body.email, body.reason)


@router.get("/store/orders/{order_id}/return")
def read_order_return(order_id: UUID, db: Db, token: Token = "") -> OrderReturnOut:
    return service.of_order(db, order_id, token)


@router.post("/store/orders/{order_id}/return", status_code=HTTPStatus.CREATED)
def request_order_return(
    order_id: UUID, body: ReturnFromLinkIn, db: Db, token: Token = ""
) -> ReturnOut:
    return service.request_from_link(db, order_id, token, body.reason)


@router.get("/staff/returns")
def list_returns(db: Db, current: CurrentStaff) -> list[StaffReturnOut]:
    return service.list_all(db, current.actor)


@router.get("/staff/pickups")
def list_pickups(db: Db, current: CurrentStaff) -> list[StaffReturnOut]:
    return service.pickups(db, current.actor)


@router.get("/staff/orders/{order_id}/return")
def read_staff_order_return(order_id: UUID, db: Db, current: CurrentStaff) -> StaffReturnOut | None:
    return service.read_of_order(db, current.actor, order_id)


@router.post(STEP + "/pickup", status_code=HTTPStatus.NO_CONTENT)
def collect_return(return_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.collect(db, current.actor, return_id)


@router.post(STEP + "/pickup-failure", status_code=HTTPStatus.NO_CONTENT)
def fail_return_pickup(return_id: UUID, body: NoteIn, db: Db, current: CurrentStaff) -> None:
    service.fail_pickup(db, current.actor, return_id, body.note)


@router.post(STEP + "/inspection", status_code=HTTPStatus.NO_CONTENT)
def inspect_return(return_id: UUID, body: InspectionIn, db: Db, current: CurrentStaff) -> None:
    service.inspect(db, current.actor, return_id, damaged=body.damaged, note=body.note)


@router.post(STEP + "/closure", status_code=HTTPStatus.NO_CONTENT)
def close_return(return_id: UUID, body: NoteIn, db: Db, current: CurrentStaff) -> None:
    service.close(db, current.actor, return_id, body.note)


@router.post(STEP + "/talo-refund", status_code=HTTPStatus.NO_CONTENT)
def send_refund(return_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.send_refund(db, current.actor, return_id)


@router.post(STEP + "/refund", status_code=HTTPStatus.NO_CONTENT)
def record_refund(return_id: UUID, body: NoteIn, db: Db, current: CurrentStaff) -> None:
    service.record_refund(db, current.actor, return_id, body.note)
