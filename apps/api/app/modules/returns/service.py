"""Taking a purchase back: the request, the goods and the money. docs/adr/0019."""

from datetime import date, timedelta
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import ColumnElement, case, select
from sqlalchemy.orm import Session

from app.core.clock import STORE_TIMEZONE, utc_now
from app.core.codes import random_code
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.audit.enums import ActorType
from app.modules.auth import service as auth
from app.modules.orders import service as orders
from app.modules.orders.enums import OrderEvent, OrderStatus
from app.modules.payments import service as payments
from app.modules.payments.enums import PaymentStatus
from app.modules.payments.schemas import RefundOut
from app.modules.returns import exchanges
from app.modules.returns.constants import LIST_LIMIT, MAX_REQUESTS_PER_WINDOW, WITHDRAWAL_DAYS
from app.modules.returns.enums import ReturnAction, ReturnEvent, ReturnStatus, ReturnStep
from app.modules.returns.models import ReturnRequest
from app.modules.returns.schemas import (
    ExchangeIn,
    ExchangeOut,
    OrderExchangeOut,
    OrderReturnOut,
    ReturnOut,
    StaffExchangeOut,
    StaffReturnOut,
)
from app.modules.shipping import service as shipping

ENTITY = "return_request"
DONE = (ReturnStatus.REFUNDED, ReturnStatus.CLOSED)


def _conflict(code: ErrorCode, message: str) -> AppError:
    return AppError(code, message, HTTPStatus.CONFLICT)


def _wrong_step() -> AppError:
    return _conflict(ErrorCode.INVALID_STATE_TRANSITION, "The procedure cannot change like that")


def _not_found() -> AppError:
    return AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)


def _record(
    db: Session,
    request: ReturnRequest,
    action: ReturnAction,
    actor_id: UUID | None = None,
    **after: object,
) -> None:
    audit.record(
        db,
        action=action,
        entity_type=ENTITY,
        entity_id=request.id,
        actor_id=actor_id,
        actor_type=ActorType.PERSON if actor_id else ActorType.SYSTEM,
        after={"status": request.status, **after},
    )


def _publish(db: Session, event: ReturnEvent, request: ReturnRequest) -> None:
    audit.publish(db, event, {"return_id": str(request.id)})


def _latest(db: Session, order_id: UUID) -> ReturnRequest | None:
    query = select(ReturnRequest).where(ReturnRequest.order_id == order_id)
    return db.scalar(query.order_by(ReturnRequest.id.desc()).limit(1))


def _stands(request: ReturnRequest, order_status: OrderStatus) -> bool:
    """A closed one is only replaced for goods that stayed with the customer."""
    return request.status != ReturnStatus.CLOSED or order_status == OrderStatus.CANCELLED


def _in_time(db: Session, order_id: UUID) -> bool:
    """Any time before delivery, and some calendar days after it."""
    delivered = orders.delivered_at(db, order_id)
    if delivered is None:
        return True
    last = delivered.astimezone(STORE_TIMEZONE).date() + timedelta(days=WITHDRAWAL_DAYS)
    return utc_now().astimezone(STORE_TIMEZONE).date() <= last


def _out(db: Session, request: ReturnRequest) -> ReturnOut:
    return ReturnOut(
        number=request.number,
        order_number=orders.facts(db, request.order_id).number,
        status=ReturnStatus(request.status),
        created_at=request.created_at,
        pickup_date=request.pickup_date,
        refunded_cents=request.refunded_cents,
    )


def _next_run(db: Session, locality_id: UUID) -> date | None:
    option = shipping.delivery_option(db, locality_id)
    return option.next_date if option else None


def _open(db: Session, order_id: UUID, reason: str) -> ReturnOut:
    """Asking twice for the same order gives the same procedure."""
    orders.sync(db, order_id, min_age=timedelta())  # money may have just arrived
    order = orders.lock(db, order_id)
    existing = _latest(db, order_id)
    if existing and _stands(existing, order.status):
        db.commit()
        return _out(db, existing)
    if not _in_time(db, order_id):
        db.commit()
        raise _conflict(ErrorCode.RETURN_TOO_LATE, "The time to take the purchase back is over")

    number = random_code()
    nothing_to_return = orders.withdraw(db, order_id, number)
    request = ReturnRequest(
        number=number,
        order_id=order_id,
        status=ReturnStatus.CLOSED if nothing_to_return else ReturnStatus.APPROVED,
        reason=reason,
        pickup_date=(
            _next_run(db, order.locality_id) if order.status == OrderStatus.DELIVERED else None
        ),
        refunded_cents=None,
    )
    db.add(request)
    db.flush()
    exchanges.cancel_scheduled(db, order_id, f"Arrepentimiento {number}")
    _record(db, request, ReturnAction.REQUESTED)
    _publish(db, ReturnEvent.REQUESTED, request)
    if request.pickup_date:
        _publish(db, ReturnEvent.PICKUP_SCHEDULED, request)
    db.commit()
    return _out(db, request)


def request_with_email(db: Session, order_number: str, email: str, reason: str) -> ReturnOut:
    """Without an account. A wrong email answers the same as a number that does not exist."""
    allowed = auth.count_attempt(db, f"return:{email.lower()}", MAX_REQUESTS_PER_WINDOW)
    db.commit()
    if not allowed:
        raise AppError(
            ErrorCode.TOO_MANY_ATTEMPTS, "Wait before trying again", HTTPStatus.TOO_MANY_REQUESTS
        )
    order_id = orders.find(db, order_number, email)
    if order_id is None:
        raise _not_found()
    return _open(db, order_id, reason)


def request_from_link(db: Session, order_id: UUID, token: str, reason: str) -> ReturnOut:
    orders.check_access(order_id, token)
    return _open(db, order_id, reason)


def _finish(
    db: Session, request: ReturnRequest, refund: RefundOut, actor_id: UUID | None, note: str
) -> None:
    request.status = ReturnStatus.REFUNDED
    request.refunded_cents, request.refund_note = refund.amount_cents, note
    action = ReturnAction.REFUND_RECORDED if actor_id else ReturnAction.REFUNDED
    _record(db, request, action, actor_id, amount_cents=refund.amount_cents)
    _publish(db, ReturnEvent.REFUNDED, request)


def _talo_note(refund: RefundOut) -> str:
    return f"Talo {refund.reference}"


def _settle(db: Session, order_id: UUID) -> None:
    """Looking at a procedure is when a pending refund is asked about."""
    payment = payments.get(db, order_id)
    if payment is None or payment.status != PaymentStatus.REFUND_PENDING:
        return
    orders.lock(db, order_id)
    request = _latest(db, order_id)
    refund = payments.check_refund(db, order_id)
    if request and refund and refund.status == PaymentStatus.REFUNDED:
        _finish(db, request, refund, None, _talo_note(refund))
    db.commit()


def of_order(db: Session, order_id: UUID, token: str) -> OrderReturnOut:
    orders.check_access(order_id, token)
    _settle(db, order_id)
    order = orders.facts(db, order_id)
    request = _latest(db, order_id)
    standing = request if request and _stands(request, order.status) else None
    return OrderReturnOut(
        request=_out(db, standing) if standing else None,
        can_request=standing is None and _in_time(db, order_id),
        exchange=exchanges.seen_by_customer(db, order_id),
    )


def _step(
    request: ReturnRequest, order_status: OrderStatus, payment: PaymentStatus | None
) -> ReturnStep:
    step = _goods_step(request, order_status)
    if step == ReturnStep.REFUND and payment == PaymentStatus.REFUND_PENDING:
        return ReturnStep.WAIT_FOR_REFUND
    return step


def _goods_step(request: ReturnRequest, order_status: OrderStatus) -> ReturnStep:
    match ReturnStatus(request.status):
        case ReturnStatus.INSPECTED:
            return ReturnStep.REFUND
        case ReturnStatus.COLLECTED:
            return ReturnStep.INSPECT
        case ReturnStatus.APPROVED:
            return {
                OrderStatus.CANCELLED: ReturnStep.REFUND,
                OrderStatus.DELIVERED: ReturnStep.PICKUP,
                OrderStatus.IN_TRANSIT: ReturnStep.WAIT_FOR_COURIER,
            }.get(order_status, ReturnStep.INSPECT)  # the courier brought the goods back
        case _:
            return ReturnStep.NONE


def _can_close(request: ReturnRequest, order_status: OrderStatus) -> bool:
    """Only while the goods of a delivered order were not inspected."""
    waiting = request.status in (ReturnStatus.APPROVED, ReturnStatus.COLLECTED)
    return waiting and order_status == OrderStatus.DELIVERED


def _staff_out(db: Session, request: ReturnRequest, *, money: bool) -> StaffReturnOut:
    order = orders.facts(db, request.order_id)
    payment = payments.get(db, request.order_id)
    return StaffReturnOut(
        id=request.id,
        number=request.number,
        status=ReturnStatus(request.status),
        step=_step(request, order.status, payment.status if payment else None),
        created_at=request.created_at,
        order_id=request.order_id,
        order_number=order.number,
        order_status=order.status,
        full_name=order.full_name,
        phone=order.phone,
        locality_name=order.locality_name,
        street=order.street,
        street_number=order.street_number,
        reference=order.reference,
        latitude=order.latitude,
        longitude=order.longitude,
        reason=request.reason,
        pickup_date=request.pickup_date,
        damaged=request.damaged,
        inspection_note=request.inspection_note,
        closing_note=request.closing_note,
        refund_note=request.refund_note if money else "",
        can_close=_can_close(request, order.status),
        refund_failed=bool(payment and payment.status == PaymentStatus.REFUND_FAILED),
        received_cents=payment.received_cents if money and payment else None,
        refunded_cents=request.refunded_cents if money else None,
    )


def _require_to_see(actor: Actor) -> bool:
    """Whether the person may see money. Whoever inspects sees the rest."""
    money = Permission.VIEW_ORDERS in actor.permissions
    if not money:
        require(actor, Permission.PREPARE_ORDERS)
    return money


def _is_done() -> ColumnElement[bool]:
    return ReturnRequest.status.in_(DONE)


def settle_pending(db: Session) -> None:
    """Asks about the refunds that Talo had not finished."""
    for order_id in list(db.scalars(select(ReturnRequest.order_id).where(~_is_done()))):
        _settle(db, order_id)


def list_all(db: Session, actor: Actor) -> list[StaffReturnOut]:
    """Those still open first, and among them the oldest."""
    money = _require_to_see(actor)
    settle_pending(db)
    done = case((_is_done(), 1), else_=0)
    query = select(ReturnRequest).order_by(done, ReturnRequest.id).limit(LIST_LIMIT)
    return [_staff_out(db, request, money=money) for request in db.scalars(query)]


def read_of_order(db: Session, actor: Actor, order_id: UUID) -> StaffReturnOut | None:
    money = _require_to_see(actor)
    _settle(db, order_id)
    request = _latest(db, order_id)
    return _staff_out(db, request, money=money) if request else None


def pickups(db: Session, actor: Actor) -> list[StaffReturnOut]:
    """What the courier has to bring from a customer's door, soonest first."""
    require(actor, Permission.DELIVER_ORDERS)
    query = (
        select(ReturnRequest)
        .where(ReturnRequest.status == ReturnStatus.APPROVED)
        .order_by(ReturnRequest.pickup_date, ReturnRequest.id)
        .limit(LIST_LIMIT)
    )
    found = [_staff_out(db, request, money=False) for request in db.scalars(query)]
    return [item for item in found if item.step == ReturnStep.PICKUP]


def _for_step(
    db: Session, actor: Actor, permission: Permission, return_id: UUID
) -> tuple[ReturnRequest, OrderStatus]:
    """The order is locked before its procedure, the same as when it is requested."""
    require(actor, permission)
    found = db.get(ReturnRequest, return_id)
    if found is None:
        raise _not_found()
    order = orders.lock(db, found.order_id)
    request = db.get_one(ReturnRequest, return_id, with_for_update=True, populate_existing=True)
    return request, order.status


def collect(db: Session, actor: Actor, return_id: UUID) -> None:
    request, order_status = _for_step(db, actor, Permission.DELIVER_ORDERS, return_id)
    if _goods_step(request, order_status) != ReturnStep.PICKUP:
        raise _wrong_step()
    request.status = ReturnStatus.COLLECTED
    _record(db, request, ReturnAction.COLLECTED, actor.user_id)
    db.commit()


def fail_pickup(db: Session, actor: Actor, return_id: UUID, reason: str) -> None:
    """It moves to the next run."""
    request, order_status = _for_step(db, actor, Permission.DELIVER_ORDERS, return_id)
    if _goods_step(request, order_status) != ReturnStep.PICKUP:
        raise _wrong_step()
    order = orders.facts(db, request.order_id)
    request.pickup_date = _next_run(db, order.locality_id) or request.pickup_date
    _record(db, request, ReturnAction.PICKUP_FAILED, actor.user_id, reason=reason)
    _publish(db, ReturnEvent.PICKUP_FAILED, request)
    db.commit()


def inspect(db: Session, actor: Actor, return_id: UUID, *, damaged: bool, note: str) -> None:
    """Fine goods go back on sale. Damaged ones stay out, for a person to decide."""
    request, order_status = _for_step(db, actor, Permission.PREPARE_ORDERS, return_id)
    if _goods_step(request, order_status) != ReturnStep.INSPECT:
        raise _wrong_step()
    if damaged and not note:
        raise AppError(
            ErrorCode.VALIDATION_ERROR, "Say what is damaged", HTTPStatus.UNPROCESSABLE_ENTITY
        )
    orders.receive_back(db, request.order_id, actor.user_id, restock=not damaged)
    request.status = ReturnStatus.INSPECTED
    request.damaged, request.inspection_note = damaged, note
    _record(db, request, ReturnAction.INSPECTED, actor.user_id, damaged=damaged)
    db.commit()


def close(db: Session, actor: Actor, return_id: UUID, note: str) -> None:
    """The customer keeps the purchase after all."""
    request, order_status = _for_step(db, actor, Permission.MANAGE_ORDERS, return_id)
    if not _can_close(request, order_status):
        raise _wrong_step()
    request.status, request.closing_note = ReturnStatus.CLOSED, note
    _record(db, request, ReturnAction.CLOSED, actor.user_id)
    db.commit()


def _for_refund(db: Session, actor: Actor, return_id: UUID) -> ReturnRequest:
    request, order_status = _for_step(db, actor, Permission.REFUND_ORDERS, return_id)
    payment = payments.get(db, request.order_id)
    if _step(request, order_status, payment.status if payment else None) != ReturnStep.REFUND:
        raise _wrong_step()
    return request


def send_refund(db: Session, actor: Actor, return_id: UUID) -> None:
    """Talo sends the money back. The procedure ends only when Talo says it did."""
    request = _for_refund(db, actor, return_id)
    refund = payments.send_refund(db, request.order_id, actor.user_id)
    if refund.status == PaymentStatus.REFUNDED:
        _finish(db, request, refund, actor.user_id, _talo_note(refund))
    else:
        _record(db, request, ReturnAction.REFUND_SENT, actor.user_id)
    db.commit()


def record_refund(db: Session, actor: Actor, return_id: UUID, note: str) -> None:
    """
    For a transfer made by other means: this only writes it down, once.
    What goes back is what was received, shipping included.
    """
    request = _for_refund(db, actor, return_id)
    amount = payments.record_refund(db, request.order_id, actor.user_id)
    if not amount:
        raise _conflict(ErrorCode.INVALID_STATE, "No money arrived for this order")
    written = RefundOut(status=PaymentStatus.REFUNDED, amount_cents=amount, reference="")
    _finish(db, request, written, actor.user_id, note)
    db.commit()


def _reopen(db: Session, event: audit.Event) -> None:
    """Money arrived for a procedure that had nothing to return."""
    request = _latest(db, UUID(event.payload["order_id"]))
    if request is None or request.status != ReturnStatus.CLOSED:
        return
    request.status = ReturnStatus.APPROVED
    _record(db, request, ReturnAction.REOPENED)


def register_handlers() -> None:
    audit.subscribe(OrderEvent.MONEY_AFTER_CANCELLING, _reopen)


def email_facts(db: Session, return_id: UUID) -> tuple[ReturnOut, str, str, UUID | None, str]:
    """What an email says, with the recipient, their name, their account and the order link."""
    request = db.get_one(ReturnRequest, return_id)
    order = orders.facts(db, request.order_id)
    link = orders.link(request.order_id)
    return _out(db, request), order.email, order.full_name, order.user_id, link


def _returning(db: Session, order_id: UUID) -> bool:
    request = _latest(db, order_id)
    return request is not None and request.status != ReturnStatus.CLOSED


def exchange_of_order(db: Session, actor: Actor, order_id: UUID) -> OrderExchangeOut:
    _require_to_see(actor)
    can_start = (
        Permission.MANAGE_ORDERS in actor.permissions
        and orders.facts(db, order_id).status == OrderStatus.DELIVERED
        and not _returning(db, order_id)
    )
    return OrderExchangeOut(
        exchange=exchanges.of_order(db, order_id),
        lines=exchanges.lines(db, order_id) if can_start else [],
    )


def start_exchange(db: Session, actor: Actor, order_id: UUID, data: ExchangeIn) -> None:
    require(actor, Permission.MANAGE_ORDERS)
    order = orders.lock(db, order_id)
    if order.status != OrderStatus.DELIVERED or _returning(db, order_id):
        raise _wrong_step()
    exchanges.create(db, actor, order_id, data)
    db.commit()


def list_exchanges(db: Session, actor: Actor) -> list[StaffExchangeOut]:
    _require_to_see(actor)
    return exchanges.list_all(db)


def exchange_visits(db: Session, actor: Actor) -> list[StaffExchangeOut]:
    require(actor, Permission.DELIVER_ORDERS)
    return exchanges.visits(db)


def exchange_email_facts(
    db: Session, exchange_id: UUID
) -> tuple[ExchangeOut, str, str, str, UUID | None, str]:
    return exchanges.email_facts(db, exchange_id)
