from enum import StrEnum


class Currency(StrEnum):
    ARS = "ARS"


class PricingAction(StrEnum):
    PRICE_CHANGED = "variant.price_changed"
