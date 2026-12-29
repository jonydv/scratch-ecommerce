"""Prices and their history. The caller decides which variants exist."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.pricing.enums import Currency, PricingAction
from app.modules.pricing.models import Price, PriceHistory

ENTITY = "variant"


def get_prices(db: Session, variant_ids: list[UUID]) -> dict[UUID, int]:
    """Cents of each variant that has a price."""
    query = select(Price).where(Price.variant_id.in_(variant_ids))
    return {price.variant_id: price.amount_cents for price in db.scalars(query)}


def set_price(db: Session, actor: Actor, variant_id: UUID, amount_cents: int) -> None:
    """Saved with the caller's transaction."""
    require(actor, Permission.EDIT_CATALOG)
    price = db.get(Price, variant_id, with_for_update=True)
    before = price.amount_cents if price else None
    if before == amount_cents:
        return
    if price is None:
        price = Price(variant_id=variant_id, currency=Currency.ARS)
        db.add(price)
    price.amount_cents = amount_cents
    db.add(PriceHistory(variant_id=variant_id, amount_cents=amount_cents, currency=Currency.ARS))
    audit.record(
        db,
        action=PricingAction.PRICE_CHANGED,
        entity_type=ENTITY,
        entity_id=variant_id,
        actor_id=actor.user_id,
        before=None if before is None else {"amount_cents": before},
        after={"amount_cents": amount_cents},
    )
