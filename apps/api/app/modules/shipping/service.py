"""Delivery localities, their fee and their days."""

from datetime import date, datetime, time, timedelta
from http import HTTPStatus
from uuid import UUID, uuid7

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import STORE_TIMEZONE, utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.shipping.constants import (
    DELIVERY_CUTOFF_HOUR,
    MAX_DAYS_AHEAD,
)
from app.modules.shipping.enums import RunZone, ShippingAction
from app.modules.shipping.models import DeliveryAttempt, DeliveryClosure, Locality
from app.modules.shipping.schemas import (
    AttemptOut,
    ClosureIn,
    DeliveryOptionOut,
    LocalityIn,
)


def next_delivery(
    weekdays: list[int], now: datetime, closed: frozenset[date] = frozenset()
) -> date | None:
    """The first delivery day after today, or after tomorrow once past the cut-off."""
    local = now.astimezone(STORE_TIMEZONE)
    first = 2 if local.hour >= DELIVERY_CUTOFF_HOUR else 1
    for days in range(first, MAX_DAYS_AHEAD + 1):
        day = local.date() + timedelta(days=days)
        if day.weekday() in weekdays and day not in closed:
            return day
    return None


def _all(db: Session) -> list[Locality]:
    return list(db.scalars(select(Locality).order_by(Locality.position)))


def delivery_options(db: Session) -> list[DeliveryOptionOut]:
    now = utc_now()
    closed = frozenset(db.scalars(select(DeliveryClosure.day)))
    return [
        DeliveryOptionOut(
            id=locality.id,
            name=locality.name,
            weekdays=locality.weekdays,
            fee_cents=locality.fee_cents,
            free_from_cents=locality.free_from_cents,
            next_date=next_delivery(locality.weekdays, now, closed),
        )
        for locality in _all(db)
        if locality.is_active
    ]


def list_localities(db: Session, actor: Actor) -> list[Locality]:
    require(actor, Permission.ACCESS_BACKOFFICE)
    return _all(db)


def update_locality(db: Session, actor: Actor, locality_id: UUID, data: LocalityIn) -> None:
    require(actor, Permission.MANAGE_SHIPPING)
    locality = db.get(Locality, locality_id, with_for_update=True)
    if locality is None:
        raise AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)
    values = data.model_dump()
    before = {key: getattr(locality, key) for key in values}
    if before == values:
        return
    for key, value in values.items():
        setattr(locality, key, value)
    audit.record(
        db,
        action=ShippingAction.LOCALITY_CHANGED,
        entity_type="locality",
        entity_id=locality.id,
        actor_id=actor.user_id,
        before=before,
        after=values,
    )
    db.commit()


def locality_names(db: Session) -> dict[UUID, str]:
    """Only where the store delivers today."""
    return {locality.id: locality.name for locality in _all(db) if locality.is_active}


def list_closures(db: Session, actor: Actor) -> list[DeliveryClosure]:
    """Those still to come, the soonest first."""
    require(actor, Permission.ACCESS_BACKOFFICE)
    today = utc_now().astimezone(STORE_TIMEZONE).date()
    query = select(DeliveryClosure).where(DeliveryClosure.day >= today)
    return list(db.scalars(query.order_by(DeliveryClosure.day)))


def _audit_closure(db: Session, actor: Actor, action: ShippingAction, closure_id: UUID) -> None:
    audit.record(
        db,
        action=action,
        entity_type="delivery_closure",
        entity_id=closure_id,
        actor_id=actor.user_id,
    )


def add_closure(db: Session, actor: Actor, data: ClosureIn) -> None:
    """Adding a day twice keeps the first note."""
    require(actor, Permission.MANAGE_SHIPPING)
    if db.scalar(select(DeliveryClosure).where(DeliveryClosure.day == data.day)):
        return
    closure = DeliveryClosure(id=uuid7(), day=data.day, note=data.note)
    db.add(closure)
    _audit_closure(db, actor, ShippingAction.CLOSURE_ADDED, closure.id)
    db.commit()


def remove_closure(db: Session, actor: Actor, closure_id: UUID) -> None:
    require(actor, Permission.MANAGE_SHIPPING)
    closure = db.get(DeliveryClosure, closure_id)
    if closure is None:
        return
    db.delete(closure)
    _audit_closure(db, actor, ShippingAction.CLOSURE_REMOVED, closure_id)
    db.commit()


def delivery_option(db: Session, locality_id: UUID) -> DeliveryOptionOut | None:
    """None where the store does not deliver."""
    return next((o for o in delivery_options(db) if o.id == locality_id), None)


def locality_zones(db: Session) -> dict[UUID, RunZone]:
    """To group what goes out on the same run."""
    return {locality.id: RunZone(locality.zone) for locality in _all(db)}


def record_attempt(
    db: Session,
    order_id: UUID,
    actor_id: UUID,
    *,
    receiver_name: str = "",
    receiver_document: str = "",
) -> None:
    """With a receiver it was delivered. Saved with the caller's transaction."""
    db.add(
        DeliveryAttempt(
            order_id=order_id,
            delivered=bool(receiver_name),
            receiver_name=receiver_name,
            receiver_document=receiver_document,
            actor_id=actor_id,
        )
    )


def attempts(db: Session, order_id: UUID) -> list[AttemptOut]:
    query = select(DeliveryAttempt).where(DeliveryAttempt.order_id == order_id)
    rows = db.scalars(query.order_by(DeliveryAttempt.id))
    return [AttemptOut.model_validate(row, from_attributes=True) for row in rows]


def close_day(db: Session, actor: Actor, day: date, note: str) -> None:
    """
    No delivery that day. Saved with the caller's transaction, which checks who may:
    suspending a run is not the same as managing the calendar.
    """
    if db.scalar(select(DeliveryClosure).where(DeliveryClosure.day == day)):
        return
    closure = DeliveryClosure(id=uuid7(), day=day, note=note)
    db.add(closure)
    db.flush()
    _audit_closure(db, actor, ShippingAction.CLOSURE_ADDED, closure.id)


def can_move_to(db: Session, day: date, new_day: date) -> bool:
    """Staff may pick a day outside the calendar of a locality, but not a closed one."""
    today = utc_now().astimezone(STORE_TIMEZONE).date()
    if not day < new_day <= today + timedelta(days=MAX_DAYS_AHEAD):
        return False
    closure = db.scalar(select(DeliveryClosure).where(DeliveryClosure.day == new_day))
    return closure is None


def date_after(db: Session, locality_id: UUID, day: date) -> date | None:
    """The next delivery of a locality once that day is over."""
    locality = db.get(Locality, locality_id)
    if locality is None:
        return None
    closed = frozenset(db.scalars(select(DeliveryClosure.day)))
    noon = datetime.combine(day, time(12), STORE_TIMEZONE)
    return next_delivery(locality.weekdays, max(noon, utc_now()), closed)
