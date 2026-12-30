from enum import StrEnum


class MovementReason(StrEnum):
    """Why the stock changed. Sales and returns get their own reasons with orders."""

    INITIAL = "initial"
    PURCHASE = "purchase"
    CORRECTION = "correction"
    DAMAGE = "damage"
    # Only written by a paid order, never chosen by a person.
    SALE = "sale"


class InventoryAction(StrEnum):
    STOCK_MOVED = "variant.stock_moved"
