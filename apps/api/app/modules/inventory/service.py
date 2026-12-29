"""Stock. The caller decides which variants exist."""

from http import HTTPStatus
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.inventory.enums import InventoryAction, MovementReason
from app.modules.inventory.models import StockLevel, StockMovement

ENTITY = "variant"


def get_levels(db: Session, variant_ids: list[UUID]) -> dict[UUID, int]:
    """Units of each variant whose stock was ever loaded, zero included."""
    query = select(StockLevel).where(StockLevel.variant_id.in_(variant_ids))
    return {level.variant_id: level.on_hand for level in db.scalars(query)}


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
