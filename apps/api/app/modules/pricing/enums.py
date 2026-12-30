from enum import StrEnum


class Currency(StrEnum):
    ARS = "ARS"


class PricingAction(StrEnum):
    PRICE_CHANGED = "variant.price_changed"
    PROMOTION_CREATED = "promotion.created"
    PROMOTION_ENDED = "promotion.ended"


class DiscountKind(StrEnum):
    PERCENT = "percent"
    FIXED_PRICE = "fixed_price"


class PromotionScope(StrEnum):
    PRODUCT = "product"
    CATEGORY = "category"
