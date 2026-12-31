"""HTTP for checkout and orders."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query

from app.dependencies import CART_HEADER, Current, CurrentStaff, Db, SessionToken
from app.modules.auth import service as auth
from app.modules.orders import service
from app.modules.orders.enums import OrderView
from app.modules.orders.schemas import (
    CheckoutIn,
    CheckoutOut,
    ConfirmOrderIn,
    DeliveredIn,
    DepartureIn,
    OrderOut,
    OwnOrderOut,
    ReasonIn,
    RouteOrderOut,
    StaffOrderOut,
    StaffOrderPageOut,
    SuspensionIn,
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
def list_orders(
    db: Db,
    current: CurrentStaff,
    view: OrderView = OrderView.ALL,
    q: Annotated[str, Query(max_length=120)] = "",
    before: UUID | None = None,
) -> StaffOrderPageOut:
    return service.list_all(db, current.actor, view_of=view, q=q, before=before)


@router.get("/staff/orders/{order_id}")
def read_staff_order(order_id: UUID, db: Db, current: CurrentStaff) -> StaffOrderOut:
    return service.read(db, current.actor, order_id)


@router.post("/staff/orders/{order_id}/confirmation", status_code=HTTPStatus.NO_CONTENT)
def confirm_order(order_id: UUID, body: ConfirmOrderIn, db: Db, current: CurrentStaff) -> None:
    service.confirm(db, current.actor, order_id, body.reason)


STEP = "/staff/orders/{order_id}"


@router.get("/staff/route")
def read_route(db: Db, current: CurrentStaff) -> list[RouteOrderOut]:
    return service.route(db, current.actor)


@router.post("/staff/route/suspension", status_code=HTTPStatus.NO_CONTENT)
def suspend_run(body: SuspensionIn, db: Db, current: CurrentStaff) -> None:
    service.suspend_run(db, current.actor, body)


@router.post("/staff/route/departure", status_code=HTTPStatus.NO_CONTENT)
def depart(body: DepartureIn, db: Db, current: CurrentStaff) -> None:
    service.depart(db, current.actor, body.order_ids)


@router.post(STEP + "/preparation", status_code=HTTPStatus.NO_CONTENT)
def prepare_order(order_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.prepare(db, current.actor, order_id)


@router.post(STEP + "/dispatch", status_code=HTTPStatus.NO_CONTENT)
def dispatch_order(order_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.dispatch(db, current.actor, order_id)


@router.post(STEP + "/delivery", status_code=HTTPStatus.NO_CONTENT)
def deliver_order(order_id: UUID, body: DeliveredIn, db: Db, current: CurrentStaff) -> None:
    service.deliver(db, current.actor, order_id, body)


@router.post(STEP + "/failure", status_code=HTTPStatus.NO_CONTENT)
def fail_order_delivery(order_id: UUID, body: ReasonIn, db: Db, current: CurrentStaff) -> None:
    service.fail_delivery(db, current.actor, order_id, body.reason)


@router.post(STEP + "/return", status_code=HTTPStatus.NO_CONTENT)
def return_order(order_id: UUID, body: ReasonIn, db: Db, current: CurrentStaff) -> None:
    service.give_up(db, current.actor, order_id, body.reason)
