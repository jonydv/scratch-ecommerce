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
    # Only written when an exchange hands the new article over.
    EXCHANGE = "exchange"


class InventoryAction(StrEnum):
    STOCK_MOVED = "variant.stock_moved"
