from enum import StrEnum


class RunZone(StrEnum):
    NORTH = "north"
    SOUTH = "south"
    LOCAL = "local"


class ShippingAction(StrEnum):
    LOCALITY_CHANGED = "locality.changed"
    CLOSURE_ADDED = "delivery_closure.added"
    CLOSURE_REMOVED = "delivery_closure.removed"
