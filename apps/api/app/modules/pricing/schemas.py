from dataclasses import dataclass
from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.modules.pricing.enums import DiscountKind, PromotionScope

MAX_PERCENT = 90
MAX_DISCOUNTED_CENTS = 10**12


@dataclass(frozen=True)
class Priced:
    """A variant and what a promotion can point at."""

    variant_id: UUID
    product_id: UUID
    category_id: UUID | None


@dataclass(frozen=True)
class Offer:
    price_cents: int
    # The struck-through price. Only when it really was charged before the promotion.
    original_cents: int | None = None


class PromotionIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    kind: DiscountKind
    value: Annotated[int, Field(gt=0, le=MAX_DISCOUNTED_CENTS)]
    scope: PromotionScope
    target_id: UUID
    # Days of the store, both included.
    first_day: date
    last_day: date

    @model_validator(mode="after")
    def check(self) -> PromotionIn:
        if self.last_day < self.first_day:
            raise ValueError("The last day is before the first one")
        if self.kind == DiscountKind.PERCENT and self.value > MAX_PERCENT:
            raise ValueError("Percentage too high")
        return self


class PromotionOut(BaseModel):
    id: UUID
    name: str
    kind: DiscountKind
    value: int
    scope: PromotionScope
    target_id: UUID
    first_day: date
    last_day: date
    ended: bool
