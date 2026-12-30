from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.cart.constants import MAX_UNITS_PER_LINE


class CartAddIn(BaseModel):
    variant_id: UUID
    quantity: Annotated[int, Field(ge=1, le=MAX_UNITS_PER_LINE)] = 1


class CartQuantityIn(BaseModel):
    # Zero takes the line out.
    quantity: Annotated[int, Field(ge=0, le=MAX_UNITS_PER_LINE)]


class CartLineOut(BaseModel):
    variant_id: UUID
    product_name: str
    product_slug: str
    option_values: dict[str, str]
    image_key: str | None
    quantity: int
    unit_price_cents: int
    total_cents: int
    # False when there are fewer units than asked: it does not count in the subtotal.
    available: bool


class CartOut(BaseModel):
    lines: list[CartLineOut]
    subtotal_cents: int
    # Lines of products that are no longer on sale.
    removed: int


class CartTokenOut(BaseModel):
    token: str
