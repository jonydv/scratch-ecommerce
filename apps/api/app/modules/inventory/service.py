"""Stock. The caller decides which variants exist."""

from datetime import datetime
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.audit.enums import ActorType
from app.modules.inventory.enums import InventoryAction, MovementReason
from app.modules.inventory.models import StockLevel, StockMovement, StockReservation

ENTITY = "variant"


def get_levels(db: Session, variant_ids: list[UUID]) -> dict[UUID, int]:
    """Units of each variant whose stock was ever loaded, zero included."""
    query = select(StockLevel).where(StockLevel.variant_id.in_(variant_ids))
    return {level.variant_id: level.on_hand for level in db.scalars(query)}


def _reserved(db: Session, variant_ids: list[UUID], *, but: UUID | None = None) -> dict[UUID, int]:
    """Units held by orders that are still waiting, except those of `but`."""
    query = (
        select(StockReservation.variant_id, func.sum(StockReservation.quantity))
        .where(
            StockReservation.variant_id.in_(variant_ids),
            StockReservation.closed_at.is_(None),
            StockReservation.expires_at > utc_now(),
        )
        .group_by(StockReservation.variant_id)
    )
    if but:
        query = query.where(StockReservation.order_id != but)
    return {variant_id: int(total) for variant_id, total in db.execute(query)}


def get_available(db: Session, variant_ids: list[UUID]) -> dict[UUID, int]:
    """Units that can be sold now: those in the shop minus those held."""
    held = _reserved(db, variant_ids)
    levels = get_levels(db, variant_ids)
    return {key: max(on_hand - held.get(key, 0), 0) for key, on_hand in levels.items()}


def _lock(db: Session, variant_ids: list[UUID]) -> dict[UUID, StockLevel]:
    """Always in the same order, so two orders cannot wait for each other."""
    query = (
        select(StockLevel)
        .where(StockLevel.variant_id.in_(variant_ids))
        .order_by(StockLevel.variant_id)
        .with_for_update()
    )
    return {level.variant_id: level for level in db.scalars(query)}


def _short() -> AppError:
    return AppError(ErrorCode.INSUFFICIENT_STOCK, "Not enough stock", HTTPStatus.CONFLICT)


def reserve(db: Session, order_id: UUID, lines: dict[UUID, int], expires_at: datetime) -> None:
    """
    Holds the units of an order, or of an exchange under its own id.
    Saved with the caller's transaction.
    """
    levels = _lock(db, list(lines))
    held = _reserved(db, list(lines))
    for variant_id, quantity in lines.items():
        level = levels.get(variant_id)
        if level is None or level.on_hand - held.get(variant_id, 0) < quantity:
            raise _short()
        db.add(
            StockReservation(
                order_id=order_id, variant_id=variant_id, quantity=quantity, expires_at=expires_at
            )
        )


def release(db: Session, order_id: UUID) -> None:
    db.execute(
        update(StockReservation)
        .where(StockReservation.order_id == order_id, StockReservation.closed_at.is_(None))
        .values(closed_at=utc_now())
    )


def sell(
    db: Session,
    order_id: UUID,
    lines: dict[UUID, int],
    actor_id: UUID | None,
    *,
    reason: MovementReason = MovementReason.SALE,
) -> bool:
    """
    Takes the units of a paid order out. False when they are no longer there, which can
    only happen to a payment that arrives after its reservation ran out.
    """
    levels = _lock(db, list(lines))
    held = _reserved(db, list(lines), but=order_id)
    for variant_id, quantity in lines.items():
        level = levels.get(variant_id)
        if level is None or level.on_hand - held.get(variant_id, 0) < quantity:
            return False
    for variant_id, quantity in lines.items():
        level = levels[variant_id]
        before = level.on_hand
        level.on_hand = before - quantity
        db.add(
            StockMovement(
                variant_id=variant_id,
                quantity=-quantity,
                reason=reason,
                actor_id=actor_id,
            )
        )
        audit.record(
            db,
            action=InventoryAction.STOCK_MOVED,
            entity_type=ENTITY,
            entity_id=variant_id,
            actor_id=actor_id,
            actor_type=ActorType.PERSON if actor_id else ActorType.SYSTEM,
            before={"on_hand": before},
            after={"on_hand": level.on_hand, "reason": reason},
        )
    release(db, order_id)
    return True


def put_back(db: Session, lines: dict[UUID, int], actor_id: UUID | None) -> None:
    """Units of a purchase that was taken back. Saved with the caller's transaction."""
    levels = _lock(db, list(lines))
    for variant_id, quantity in lines.items():
        level = levels[variant_id]
        before = level.on_hand
        level.on_hand = before + quantity
        db.add(
            StockMovement(
                variant_id=variant_id,
                quantity=quantity,
                reason=MovementReason.RETURN,
                actor_id=actor_id,
            )
        )
        audit.record(
            db,
            action=InventoryAction.STOCK_MOVED,
            entity_type=ENTITY,
            entity_id=variant_id,
            actor_id=actor_id,
            actor_type=ActorType.PERSON if actor_id else ActorType.SYSTEM,
            before={"on_hand": before},
            after={"on_hand": level.on_hand, "reason": MovementReason.RETURN},
        )


def adjust(
    db: Session, actor: Actor, variant_id: UUID, *, quantity: int, reason: MovementReason
) -> int:
    """Records a movement and returns the new balance. Saved with the caller's transaction."""
    require(actor, Permission.ADJUST_STOCK)
    db.execute(insert(StockLevel).values(variant_id=variant_id, on_hand=0).on_conflict_do_nothing())
    # Locked, so two adjustments at once are added up one after the other.
    level = db.execute(
        select(StockLevel).where(StockLevel.variant_id == variant_id).with_for_update()
    ).scalar_one()
    before = level.on_hand
    if before + quantity < 0:
        raise AppError(
            ErrorCode.INSUFFICIENT_STOCK, "Stock cannot be negative", HTTPStatus.CONFLICT
        )
    level.on_hand = before + quantity
    db.add(
        StockMovement(
            variant_id=variant_id, quantity=quantity, reason=reason, actor_id=actor.user_id
        )
    )
    audit.record(
        db,
        action=InventoryAction.STOCK_MOVED,
        entity_type=ENTITY,
        entity_id=variant_id,
        actor_id=actor.user_id,
        before={"on_hand": before},
        after={"on_hand": level.on_hand, "reason": reason},
    )
    return level.on_hand
