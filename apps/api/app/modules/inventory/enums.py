from enum import StrEnum


class MovementReason(StrEnum):
    """Why the stock changed. Sales and returns get their own reasons with orders."""

    INITIAL = "initial"
    PURCHASE = "purchase"
    CORRECTION = "correction"
    DAMAGE = "damage"


class InventoryAction(StrEnum):
    STOCK_MOVED = "variant.stock_moved"
