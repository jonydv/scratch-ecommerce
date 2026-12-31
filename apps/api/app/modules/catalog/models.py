from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class Category(TableWithId):
    __tablename__ = "categories"

    name: Mapped[str]
    slug: Mapped[str] = mapped_column(unique=True)
    # Clothing and footwear cannot be published without a size guide.
    requires_size_guide: Mapped[bool]
    # The order in which the store lists them.
    position: Mapped[int]
    # Its picture, or none. A new one gets a new identifier, so a new address.
    image_id: Mapped[UUID | None]


class Product(TableWithId):
    __tablename__ = "products"

    name: Mapped[str]
    slug: Mapped[str] = mapped_column(unique=True)
    description: Mapped[str]
    # The same without the format, which is what the search looks at.
    description_text: Mapped[str]
    brand: Mapped[str]
    category_id: Mapped[UUID | None] = mapped_column(ForeignKey("categories.id"), index=True)
    size_guide: Mapped[str]
    # Chosen by the team to be shown first on the home.
    is_featured: Mapped[bool]
    status: Mapped[str] = mapped_column(index=True)
    # [{"name": "Talle", "values": ["S", "M"]}], in the order they are offered.
    options: Mapped[list[dict[str, object]]] = mapped_column(JSONB)


class ProductImage(TableWithId):
    """The file is in the storage, under a key made from both identifiers."""

    __tablename__ = "product_images"

    product_id: Mapped[UUID] = mapped_column(ForeignKey("products.id"), index=True)
    # A value of the colour option, or empty for a photo of the whole product.
    color: Mapped[str]
    width: Mapped[int]
    height: Mapped[int]


class Variant(TableWithId):
    """Every product has at least one, so price, stock and cart work the same for all."""

    __tablename__ = "variants"

    product_id: Mapped[UUID] = mapped_column(ForeignKey("products.id"), index=True)
    sku: Mapped[str] = mapped_column(unique=True)
    # {"Talle": "S"}. Empty for a product without options.
    option_values: Mapped[dict[str, str]] = mapped_column(JSONB)
    barcode: Mapped[str]
    weight_grams: Mapped[int | None]
    length_mm: Mapped[int | None]
    width_mm: Mapped[int | None]
    height_mm: Mapped[int | None]
    is_active: Mapped[bool]
