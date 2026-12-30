"""Prices, their history and promotions. The caller decides which variants exist."""

from datetime import date, datetime, time, timedelta
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.pricing.constants import STORE_TIMEZONE
from app.modules.pricing.enums import Currency, DiscountKind, PricingAction, PromotionScope
from app.modules.pricing.models import Price, PriceHistory, Promotion
from app.modules.pricing.schemas import Offer, Priced, PromotionIn, PromotionOut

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


def _discounted(promotion: Promotion, regular: int) -> int:
    if promotion.kind == DiscountKind.PERCENT:
        return max(1, regular * (100 - promotion.value) // 100)
    return promotion.value


def _price_at(db: Session, variant_id: UUID, moment: datetime) -> int | None:
    query = (
        select(PriceHistory.amount_cents)
        .where(PriceHistory.variant_id == variant_id, PriceHistory.created_at <= moment)
        .order_by(PriceHistory.id.desc())
        .limit(1)
    )
    return db.scalar(query)


def get_offers(db: Session, variants: list[Priced]) -> dict[UUID, Offer]:
    """What each variant costs now. With several promotions the best one wins, without adding up."""
    now = utc_now()
    regular = get_prices(db, [v.variant_id for v in variants])
    targets = {v.product_id for v in variants} | {v.category_id for v in variants if v.category_id}
    query = select(Promotion).where(
        Promotion.target_id.in_(targets), Promotion.starts_at <= now, Promotion.ends_at > now
    )
    running = list(db.scalars(query))
    offers = {}
    for variant in variants:
        price = regular.get(variant.variant_id)
        if price is None:
            continue
        ids = {
            PromotionScope.PRODUCT: variant.product_id,
            PromotionScope.CATEGORY: variant.category_id,
        }
        mine = [p for p in running if ids[PromotionScope(p.scope)] == p.target_id]
        best = min(mine, key=lambda p: _discounted(p, price), default=None)
        if best is None or _discounted(best, price) >= price:
            offers[variant.variant_id] = Offer(price)
            continue
        discounted = _discounted(best, price)
        # A price raised during the promotion, or just for it, is never shown as the old one.
        before = _price_at(db, variant.variant_id, best.starts_at)
        original = min(before, price) if before else None
        if original is not None and original <= discounted:
            original = None
        offers[variant.variant_id] = Offer(discounted, original)
    return offers


def _start_of(day: date) -> datetime:
    return datetime.combine(day, time.min, STORE_TIMEZONE)


def create_promotion(db: Session, actor: Actor, data: PromotionIn) -> UUID:
    """The caller checks that the product or category exists."""
    require(actor, Permission.EDIT_CATALOG)
    promotion = Promotion(
        **data.model_dump(exclude={"first_day", "last_day"}),
        starts_at=_start_of(data.first_day),
        ends_at=_start_of(data.last_day + timedelta(days=1)),
    )
    db.add(promotion)
    db.flush()
    audit.record(
        db,
        action=PricingAction.PROMOTION_CREATED,
        entity_type="promotion",
        entity_id=promotion.id,
        actor_id=actor.user_id,
        after=data.model_dump(mode="json"),
    )
    db.commit()
    return promotion.id


def list_promotions(db: Session, actor: Actor) -> list[PromotionOut]:
    """Newest first. Old ones stay, to know what was offered."""
    require(actor, Permission.ACCESS_BACKOFFICE)
    now = utc_now()
    query = select(Promotion).order_by(Promotion.id.desc()).limit(100)
    return [
        PromotionOut(
            id=p.id,
            name=p.name,
            kind=DiscountKind(p.kind),
            value=p.value,
            scope=PromotionScope(p.scope),
            target_id=p.target_id,
            first_day=p.starts_at.astimezone(STORE_TIMEZONE).date(),
            last_day=(p.ends_at.astimezone(STORE_TIMEZONE) - timedelta(seconds=1)).date(),
            ended=p.ends_at <= now,
        )
        for p in db.scalars(query)
    ]


def end_promotion(db: Session, actor: Actor, promotion_id: UUID) -> None:
    require(actor, Permission.EDIT_CATALOG)
    promotion = db.get(Promotion, promotion_id, with_for_update=True)
    if promotion is None:
        raise AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)
    now = utc_now()
    if promotion.ends_at <= now:
        return
    # One that had not started keeps a valid period, entirely in the past.
    promotion.starts_at = min(promotion.starts_at, now - timedelta(seconds=1))
    promotion.ends_at = now
    audit.record(
        db,
        action=PricingAction.PROMOTION_ENDED,
        entity_type="promotion",
        entity_id=promotion.id,
        actor_id=actor.user_id,
    )
    db.commit()
