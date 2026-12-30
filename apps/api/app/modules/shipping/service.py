"""Delivery localities, their fee and their days."""

from datetime import date, datetime, timedelta
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.shipping.constants import DAYS_IN_WEEK, STORE_TIMEZONE
from app.modules.shipping.enums import ShippingAction
from app.modules.shipping.models import Locality
from app.modules.shipping.schemas import DeliveryOptionOut, LocalityIn


def next_delivery(weekdays: list[int], now: datetime) -> date | None:
    """The first delivery day after today. The cut-off hour of each run is not decided yet."""
    today = now.astimezone(STORE_TIMEZONE).date()
    for days in range(1, DAYS_IN_WEEK + 1):
        day = today + timedelta(days=days)
        if day.weekday() in weekdays:
            return day
    return None


def _all(db: Session) -> list[Locality]:
    return list(db.scalars(select(Locality).order_by(Locality.position)))


def delivery_options(db: Session) -> list[DeliveryOptionOut]:
    now = utc_now()
    return [
        DeliveryOptionOut(
            id=locality.id,
            name=locality.name,
            fee_cents=locality.fee_cents,
            next_date=next_delivery(locality.weekdays, now),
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
