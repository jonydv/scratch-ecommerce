from enum import StrEnum


class MovementReason(StrEnum):
    """Why the stock changed."""

    INITIAL = "initial"
    PURCHASE = "purchase"
    CORRECTION = "correction"
    DAMAGE = "damage"
    # Only written by a paid order, never chosen by a person.
    SALE = "sale"
    # Only written by a purchase taken back.
    RETURN = "return"


class InventoryAction(StrEnum):
    STOCK_MOVED = "variant.stock_moved"
