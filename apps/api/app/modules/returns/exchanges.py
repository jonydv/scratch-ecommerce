"""
Changing a delivered article for another size or colour, at the same price. In one visit
the courier hands the new one over and brings the old one back. docs/adr/0021.
"""

from datetime import date, timedelta
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.audit.enums import ActorType
from app.modules.catalog import service as catalog
from app.modules.inventory import service as inventory
from app.modules.inventory.enums import MovementReason
from app.modules.orders import service as orders
from app.modules.orders.enums import OrderStatus
from app.modules.returns.constants import EXCHANGE_HOLD_DAYS, LIST_LIMIT
from app.modules.returns.enums import ExchangeStatus, ReturnAction, ReturnEvent
from app.modules.returns.models import Exchange
from app.modules.returns.schemas import (
    ExchangeIn,
    ExchangeLineOut,
    ExchangeOut,
    StaffExchangeOut,
)
from app.modules.shipping import service as shipping

ENTITY = "exchange"
OPEN = (ExchangeStatus.SCHEDULED, ExchangeStatus.HANDED_OVER)


def _conflict(code: ErrorCode, message: str) -> AppError:
    return AppError(code, message, HTTPStatus.CONFLICT)


def _wrong_step() -> AppError:
    return _conflict(ErrorCode.INVALID_STATE_TRANSITION, "The exchange cannot change like that")


def _not_found() -> AppError:
    return AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)


def _record(
    db: Session,
    exchange: Exchange,
    action: ReturnAction,
    actor_id: UUID | None = None,
    **after: object,
) -> None:
    audit.record(
        db,
        action=action,
        entity_type=ENTITY,
        entity_id=exchange.id,
        actor_id=actor_id,
        actor_type=ActorType.PERSON if actor_id else ActorType.SYSTEM,
        after={"status": exchange.status, **after},
    )


def _publish(db: Session, event: ReturnEvent, exchange: Exchange) -> None:
    audit.publish(db, event, {"exchange_id": str(exchange.id)})


def _latest(db: Session, order_id: UUID) -> Exchange | None:
    query = select(Exchange).where(Exchange.order_id == order_id)
    return db.scalar(query.order_by(Exchange.id.desc()).limit(1))


def _next_run(db: Session, locality_id: UUID) -> date | None:
    option = shipping.delivery_option(db, locality_id)
    return option.next_date if option else None


def _out(exchange: Exchange) -> ExchangeOut:
    return ExchangeOut.model_validate(exchange, from_attributes=True)


def _staff_out(db: Session, exchange: Exchange) -> StaffExchangeOut:
    order = orders.facts(db, exchange.order_id)
    return StaffExchangeOut(
        **_out(exchange).model_dump(),
        id=exchange.id,
        created_at=exchange.created_at,
        order_id=exchange.order_id,
        order_number=order.number,
        full_name=order.full_name,
        phone=order.phone,
        locality_name=order.locality_name,
        street=order.street,
        street_number=order.street_number,
        reference=order.reference,
        latitude=order.latitude,
        longitude=order.longitude,
        damaged=exchange.damaged,
        inspection_note=exchange.inspection_note,
        closing_note=exchange.closing_note,
    )


def seen_by_customer(db: Session, order_id: UUID) -> ExchangeOut | None:
    exchange = _latest(db, order_id)
    if exchange is None or exchange.status == ExchangeStatus.CANCELLED:
        return None
    return _out(exchange)


def of_order(db: Session, order_id: UUID) -> StaffExchangeOut | None:
    exchange = _latest(db, order_id)
    return _staff_out(db, exchange) if exchange else None


def lines(db: Session, order_id: UUID) -> list[ExchangeLineOut]:
    """What could be changed, and for what. The caller checks the order allows it."""
    latest = _latest(db, order_id)
    if latest and latest.status in OPEN:
        return []
    items = orders.items(db, order_id)
    choices = {item.id: catalog.exchange_choices(db, item.variant_id) for item in items}
    return [
        ExchangeLineOut(
            item_id=item.id,
            product_name=item.product_name,
            option_values=item.option_values,
            quantity=item.quantity,
            choices=choices[item.id],
        )
        for item in items
        if choices[item.id]
    ]


def create(db: Session, actor: Actor, order_id: UUID, data: ExchangeIn) -> None:
    """The new units are held until the visit. The caller holds the order's lock."""
    line = next((line for line in lines(db, order_id) if line.item_id == data.item_id), None)
    choice = next((c for c in line.choices if c.id == data.variant_id), None) if line else None
    if line is None or choice is None or data.quantity > line.quantity:
        raise _wrong_step()
    order = orders.facts(db, order_id)
    exchange = Exchange(
        order_id=order_id,
        order_item_id=data.item_id,
        new_variant_id=data.variant_id,
        product_name=line.product_name,
        old_option_values=line.option_values,
        new_option_values=choice.option_values,
        quantity=data.quantity,
        status=ExchangeStatus.SCHEDULED,
        visit_date=_next_run(db, order.locality_id),
    )
    db.add(exchange)
    db.flush()
    expires = utc_now() + timedelta(days=EXCHANGE_HOLD_DAYS)
    inventory.reserve(db, exchange.id, {data.variant_id: data.quantity}, expires)
    _record(db, exchange, ReturnAction.EXCHANGE_SCHEDULED, actor.user_id)
    _publish(db, ReturnEvent.EXCHANGE_SCHEDULED, exchange)


def _cancel(db: Session, exchange: Exchange, note: str, actor_id: UUID | None) -> None:
    inventory.release(db, exchange.id)
    exchange.status, exchange.closing_note = ExchangeStatus.CANCELLED, note
    _record(db, exchange, ReturnAction.EXCHANGE_CANCELLED, actor_id)


def cancel_scheduled(db: Session, order_id: UUID, note: str) -> None:
    """For a customer who takes the whole purchase back before the visit."""
    exchange = _latest(db, order_id)
    if exchange and exchange.status == ExchangeStatus.SCHEDULED:
        _cancel(db, exchange, note, None)


def _for_step(
    db: Session, actor: Actor, permission: Permission, exchange_id: UUID, status: ExchangeStatus
) -> Exchange:
    """The order is locked before its exchange, the same as when it is created."""
    require(actor, permission)
    found = db.get(Exchange, exchange_id)
    if found is None:
        raise _not_found()
    orders.lock(db, found.order_id)
    exchange = db.get_one(Exchange, exchange_id, with_for_update=True, populate_existing=True)
    if exchange.status != status:
        raise _wrong_step()
    return exchange


def hand_over(db: Session, actor: Actor, exchange_id: UUID) -> None:
    """The customer has the new article and the courier the old one."""
    exchange = _for_step(
        db, actor, Permission.DELIVER_ORDERS, exchange_id, ExchangeStatus.SCHEDULED
    )
    if orders.facts(db, exchange.order_id).status != OrderStatus.DELIVERED:
        raise _wrong_step()
    units = {exchange.new_variant_id: exchange.quantity}
    if not inventory.sell(db, exchange.id, units, actor.user_id, reason=MovementReason.EXCHANGE):
        raise _conflict(ErrorCode.INSUFFICIENT_STOCK, "Not enough stock")
    exchange.old_variant_id = orders.swap_item(
        db,
        exchange.order_id,
        exchange.order_item_id,
        variant_id=exchange.new_variant_id,
        option_values=exchange.new_option_values,
        quantity=exchange.quantity,
    )
    exchange.status = ExchangeStatus.HANDED_OVER
    _record(db, exchange, ReturnAction.EXCHANGE_HANDED_OVER, actor.user_id)
    db.commit()


def fail_visit(db: Session, actor: Actor, exchange_id: UUID, reason: str) -> None:
    """It moves to the next run."""
    exchange = _for_step(
        db, actor, Permission.DELIVER_ORDERS, exchange_id, ExchangeStatus.SCHEDULED
    )
    order = orders.facts(db, exchange.order_id)
    exchange.visit_date = _next_run(db, order.locality_id) or exchange.visit_date
    _record(db, exchange, ReturnAction.EXCHANGE_VISIT_FAILED, actor.user_id, reason=reason)
    _publish(db, ReturnEvent.EXCHANGE_VISIT_FAILED, exchange)
    db.commit()


def inspect(db: Session, actor: Actor, exchange_id: UUID, *, damaged: bool, note: str) -> None:
    """A fine article goes back on sale. A damaged one stays out, for a person to decide."""
    exchange = _for_step(
        db, actor, Permission.PREPARE_ORDERS, exchange_id, ExchangeStatus.HANDED_OVER
    )
    if damaged and not note:
        raise AppError(
            ErrorCode.VALIDATION_ERROR, "Say what is damaged", HTTPStatus.UNPROCESSABLE_ENTITY
        )
    if not damaged and exchange.old_variant_id:
        inventory.put_back(db, {exchange.old_variant_id: exchange.quantity}, actor.user_id)
    exchange.status = ExchangeStatus.EXCHANGED
    exchange.damaged, exchange.inspection_note = damaged, note
    _record(db, exchange, ReturnAction.EXCHANGE_INSPECTED, actor.user_id, damaged=damaged)
    db.commit()


def cancel(db: Session, actor: Actor, exchange_id: UUID, note: str) -> None:
    """Only before the visit: after it the customer already has the new article."""
    exchange = _for_step(db, actor, Permission.MANAGE_ORDERS, exchange_id, ExchangeStatus.SCHEDULED)
    _cancel(db, exchange, note, actor.user_id)
    db.commit()


def list_all(db: Session) -> list[StaffExchangeOut]:
    """Those still open first, and among them the oldest."""
    done = case((Exchange.status.in_(OPEN), 0), else_=1)
    query = select(Exchange).order_by(done, Exchange.id).limit(LIST_LIMIT)
    return [_staff_out(db, exchange) for exchange in db.scalars(query)]


def visits(db: Session) -> list[StaffExchangeOut]:
    query = (
        select(Exchange)
        .where(Exchange.status == ExchangeStatus.SCHEDULED)
        .order_by(Exchange.visit_date, Exchange.id)
        .limit(LIST_LIMIT)
    )
    return [_staff_out(db, exchange) for exchange in db.scalars(query)]


def email_facts(
    db: Session, exchange_id: UUID
) -> tuple[ExchangeOut, str, str, str, UUID | None, str]:
    """What an email says: the exchange, order number, recipient, name, account and link."""
    exchange = db.get_one(Exchange, exchange_id)
    order = orders.facts(db, exchange.order_id)
    link = orders.link(exchange.order_id)
    return _out(exchange), order.number, order.email, order.full_name, order.user_id, link
