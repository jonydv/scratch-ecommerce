"""HTTP for checkout and orders."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header

from app.dependencies import CART_HEADER, Current, CurrentStaff, Db, SessionToken
from app.modules.auth import service as auth
from app.modules.orders import service
from app.modules.orders.schemas import (
    CheckoutIn,
    CheckoutOut,
    ConfirmOrderIn,
    DeliveredIn,
    FulfilmentOrderOut,
    OrderOut,
    OwnOrderOut,
    ReasonIn,
    StaffOrderOut,
    StaffOrderPageOut,
)

ORDER_HEADER = "x-order-token"

router = APIRouter(tags=["orders"])


@router.post("/store/orders", status_code=HTTPStatus.CREATED)
def place_order(
    body: CheckoutIn,
    db: Db,
    session: SessionToken = "",
    cart_token: Annotated[str, Header(alias=CART_HEADER)] = "",
) -> CheckoutOut:
    # Buying needs no account; with one, the order shows up in it.
    user_id = auth.authenticate(db, session).user_id if session else None
    return service.place(db, cart_token, body, user_id)


@router.get("/store/orders/{order_id}")
def read_order(
    order_id: UUID, db: Db, token: Annotated[str, Header(alias=ORDER_HEADER)] = ""
) -> OrderOut:
    return service.view(db, order_id, token)


@router.get("/users/me/orders")
def list_own_orders(db: Db, current: Current) -> list[OwnOrderOut]:
    return service.list_own(db, current.user_id)


@router.get("/staff/orders")
def list_orders(db: Db, current: CurrentStaff, before: UUID | None = None) -> StaffOrderPageOut:
    return service.list_all(db, current.actor, before=before)


@router.get("/staff/orders/{order_id}")
def read_staff_order(order_id: UUID, db: Db, current: CurrentStaff) -> StaffOrderOut:
    return service.read(db, current.actor, order_id)


@router.post("/staff/orders/{order_id}/confirmation", status_code=HTTPStatus.NO_CONTENT)
def confirm_order(order_id: UUID, body: ConfirmOrderIn, db: Db, current: CurrentStaff) -> None:
    service.confirm(db, current.actor, order_id, body.reason)


FULFILMENT = "/staff/fulfilment"


@router.get(FULFILMENT)
def list_to_fulfil(db: Db, current: CurrentStaff) -> list[FulfilmentOrderOut]:
    return service.to_fulfil(db, current.actor)


@router.post(FULFILMENT + "/{order_id}/preparation", status_code=HTTPStatus.NO_CONTENT)
def prepare_order(order_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.prepare(db, current.actor, order_id)


@router.post(FULFILMENT + "/{order_id}/dispatch", status_code=HTTPStatus.NO_CONTENT)
def dispatch_order(order_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.dispatch(db, current.actor, order_id)


@router.post(FULFILMENT + "/{order_id}/delivery", status_code=HTTPStatus.NO_CONTENT)
def deliver_order(order_id: UUID, body: DeliveredIn, db: Db, current: CurrentStaff) -> None:
    service.deliver(db, current.actor, order_id, body)


@router.post(FULFILMENT + "/{order_id}/failure", status_code=HTTPStatus.NO_CONTENT)
def fail_order_delivery(order_id: UUID, body: ReasonIn, db: Db, current: CurrentStaff) -> None:
    service.fail_delivery(db, current.actor, order_id, body.reason)


@router.post(FULFILMENT + "/{order_id}/return", status_code=HTTPStatus.NO_CONTENT)
def return_order(order_id: UUID, body: ReasonIn, db: Db, current: CurrentStaff) -> None:
    service.give_up(db, current.actor, order_id, body.reason)
