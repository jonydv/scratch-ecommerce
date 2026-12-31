from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, model_validator

from app.core import rich_text
from app.modules.catalog.constants import (
    MAX_OPTION_VALUES,
    MAX_OPTIONS,
    MAX_SEARCH_LENGTH,
    MAX_SKU_LENGTH,
    MAX_VARIANTS,
)
from app.modules.catalog.enums import MissingItem, ProductSort, ProductStatus
from app.modules.inventory.enums import MovementReason

MAX_PRICE_CENTS = 10**12
MAX_QUANTITY = 1_000_000
MAX_MEASURE = 1_000_000

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
# The limit counts the tags too.
FormattedText = Annotated[
    str, StringConstraints(max_length=20_000), AfterValidator(rich_text.clean)
]
OptionValue = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Sku = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        max_length=MAX_SKU_LENGTH,
        pattern=r"^[A-Za-z0-9._-]+$",
    ),
]
Measure = Annotated[int, Field(gt=0, le=MAX_MEASURE)]


class CategoryIn(BaseModel):
    name: Name
    requires_size_guide: bool = False


class CategoryOrderIn(BaseModel):
    """Every category, in the order to show them."""

    ids: list[UUID] = Field(min_length=1, max_length=500)


class CategoryOut(BaseModel):
    id: UUID
    name: str
    slug: str
    requires_size_guide: bool
    image_key: str | None = None


class OptionIn(BaseModel):
    name: OptionValue
    values: list[OptionValue] = Field(min_length=1, max_length=MAX_OPTION_VALUES)


class OptionOut(BaseModel):
    name: str
    values: list[str]


class ProductDataIn(BaseModel):
    name: Name
    description: FormattedText = ""
    brand: ShortText = ""
    category_id: UUID | None = None
    size_guide: FormattedText = ""
    is_featured: bool = False


class ProductIn(ProductDataIn):
    options: list[OptionIn] = Field(default=[], max_length=MAX_OPTIONS)

    @model_validator(mode="after")
    def check_options(self) -> ProductIn:
        names = [option.name.casefold() for option in self.options]
        combinations = 1
        for option in self.options:
            combinations *= len(option.values)
            if len({value.casefold() for value in option.values}) != len(option.values):
                raise ValueError("Repeated option value")
        if len(set(names)) != len(names) or combinations > MAX_VARIANTS:
            raise ValueError("Repeated option or too many variants")
        return self


class VariantIn(BaseModel):
    sku: Sku
    price_cents: Annotated[int, Field(gt=0, le=MAX_PRICE_CENTS)] | None = None
    barcode: ShortText = ""
    weight_grams: Measure | None = None
    length_mm: Measure | None = None
    width_mm: Measure | None = None
    height_mm: Measure | None = None
    is_active: bool = True


class StockMovementIn(BaseModel):
    quantity: Annotated[int, Field(ge=-MAX_QUANTITY, le=MAX_QUANTITY)]
    # A sale is only written by a paid order.
    reason: Literal[
        MovementReason.INITIAL,
        MovementReason.PURCHASE,
        MovementReason.CORRECTION,
        MovementReason.DAMAGE,
    ]


class StatusIn(BaseModel):
    status: ProductStatus


class VariantOut(BaseModel):
    id: UUID
    sku: str
    option_values: dict[str, str]
    barcode: str
    weight_grams: int | None
    length_mm: int | None
    width_mm: int | None
    height_mm: int | None
    is_active: bool
    price_cents: int | None
    stock: int | None


class ImageOut(BaseModel):
    id: UUID
    key: str
    color: str
    width: int
    height: int


class ProductOut(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str
    brand: str
    category_id: UUID | None
    size_guide: str
    is_featured: bool
    status: ProductStatus
    options: list[OptionOut]
    variants: list[VariantOut]
    images: list[ImageOut]
    missing: list[MissingItem]


class ProductSummaryOut(BaseModel):
    id: UUID
    name: str
    status: ProductStatus
    variant_count: int
    image_key: str | None


class ProductPageOut(BaseModel):
    items: list[ProductSummaryOut]
    next_cursor: UUID | None


class CreatedOut(BaseModel):
    id: UUID


class StoreFilters(BaseModel):
    """What a visitor asks the catalogue for."""

    category: str | None = None
    q: str = Field("", max_length=MAX_SEARCH_LENGTH)
    featured: bool = False
    on_sale: bool = False
    in_stock: bool = False
    sort: ProductSort = ProductSort.NEWEST


class StoreCategoryOut(BaseModel):
    name: str
    slug: str
    image_key: str | None = None


class StoreProductSummaryOut(BaseModel):
    id: UUID
    name: str
    slug: str
    # The lowest among its variants.
    price_cents: int
    original_price_cents: int | None
    price_varies: bool
    image_key: str | None
    available: bool


class StoreProductPageOut(BaseModel):
    items: list[StoreProductSummaryOut]
    next_cursor: UUID | None


class StoreVariantOut(BaseModel):
    id: UUID
    option_values: dict[str, str]
    price_cents: int
    original_price_cents: int | None
    available: bool


class StoreImageOut(BaseModel):
    key: str
    color: str
    width: int
    height: int


class StoreProductOut(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str
    # Without the format, for search engines.
    description_text: str
    brand: str
    category: StoreCategoryOut | None
    size_guide: str
    options: list[OptionOut]
    variants: list[StoreVariantOut]
    images: list[StoreImageOut]


class LowStockOut(BaseModel):
    """A variant of a published product that is running out."""

    product_id: UUID
    product_name: str
    option_values: dict[str, str]
    available: int


class VariantChoice(BaseModel):
    """Another variant an article can be changed for."""

    id: UUID
    option_values: dict[str, str]
    available: int


class SellableVariant(BaseModel):
    """A variant with what the cart needs to show and to check it."""

    id: UUID
    product_name: str
    product_slug: str
    option_values: dict[str, str]
    price_cents: int
    original_price_cents: int | None
    stock: int
    image_key: str | None
