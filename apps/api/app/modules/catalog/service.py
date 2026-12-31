"""Categories, products and variants. Price and stock belong to their own modules."""

import re
import unicodedata
from http import HTTPStatus
from itertools import product as combine
from typing import Any
from uuid import UUID, uuid7

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import images, rich_text
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.integrations.storage import get_storage
from app.modules.audit import service as audit
from app.modules.catalog.constants import (
    CATEGORY_IMAGE_MAX_SIDE_PIXELS,
    COLOR_OPTION_NAME,
    LOW_STOCK_LIMIT,
    LOW_STOCK_THRESHOLD,
    MAX_PRODUCT_PHOTOS,
    MAX_SKU_LENGTH,
    PAGE_SIZE,
)
from app.modules.catalog.enums import CatalogAction, MissingItem, ProductStatus
from app.modules.catalog.models import Category, Product, ProductImage, Variant
from app.modules.catalog.schemas import (
    CategoryIn,
    CategoryOut,
    ImageOut,
    LowStockOut,
    ProductDataIn,
    ProductIn,
    ProductOut,
    ProductSummaryOut,
    SellableVariant,
    VariantChoice,
    VariantIn,
    VariantOut,
)
from app.modules.inventory import service as inventory
from app.modules.inventory.enums import MovementReason
from app.modules.pricing import service as pricing
from app.modules.pricing.enums import PromotionScope
from app.modules.pricing.schemas import Priced, PromotionIn

PRODUCT = "product"
VARIANT = "variant"

# Allowed changes of status. A product with sales will never be deleted, only archived.
TRANSITIONS = {
    ProductStatus.DRAFT: {ProductStatus.PUBLISHED, ProductStatus.ARCHIVED},
    ProductStatus.PUBLISHED: {ProductStatus.DRAFT, ProductStatus.ARCHIVED},
    ProductStatus.ARCHIVED: {ProductStatus.DRAFT},
}


def slugify(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def not_found() -> AppError:
    return AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)


def _conflict(code: ErrorCode, message: str) -> AppError:
    return AppError(code, message, HTTPStatus.CONFLICT)


def _free_slug(db: Session, model: type[Category] | type[Product], name: str) -> str:
    base = slugify(name) or "item"
    taken = set(db.scalars(select(model.slug).where(model.slug.like(f"{base}%"))))
    slug, number = base, 2
    while slug in taken:
        slug, number = f"{base}-{number}", number + 1
    return slug


def category_image_key(image_id: UUID) -> str:
    return f"categories/{image_id}.webp"


def ordered_categories() -> Select[Category]:
    return select(Category).order_by(Category.position, Category.id)


def list_categories(db: Session, actor: Actor) -> list[CategoryOut]:
    require(actor, Permission.ACCESS_BACKOFFICE)
    return [
        CategoryOut(
            id=category.id,
            name=category.name,
            slug=category.slug,
            requires_size_guide=category.requires_size_guide,
            image_key=category_image_key(category.image_id) if category.image_id else None,
        )
        for category in db.scalars(ordered_categories())
    ]


def _category(db: Session, category_id: UUID) -> Category:
    category = db.get(Category, category_id, with_for_update=True)
    if category is None:
        raise not_found()
    return category


def _audit_category(db: Session, actor: Actor, category_id: UUID, change: str) -> None:
    audit.record(
        db,
        action=CatalogAction.CATEGORY_CHANGED,
        entity_type="category",
        entity_id=category_id,
        actor_id=actor.user_id,
        after={"change": change},
    )


def move_category_up(db: Session, actor: Actor, category_id: UUID) -> None:
    require(actor, Permission.EDIT_CATALOG)
    categories = list(db.scalars(ordered_categories().with_for_update()))
    index = next((i for i, item in enumerate(categories) if item.id == category_id), None)
    if index is None:
        raise not_found()
    if index == 0:
        return
    categories[index - 1], categories[index] = categories[index], categories[index - 1]
    for position, category in enumerate(categories, start=1):
        category.position = position
    _audit_category(db, actor, category_id, "order")
    db.commit()


def reorder_categories(db: Session, actor: Actor, ids: list[UUID]) -> None:
    require(actor, Permission.EDIT_CATALOG)
    categories = {item.id: item for item in db.scalars(ordered_categories().with_for_update())}
    # Someone added one, or one was sent twice: the order on screen is out of date.
    if sorted(ids) != sorted(categories):
        raise AppError(ErrorCode.INVALID_STATE, "The categories changed", HTTPStatus.CONFLICT)
    for position, category_id in enumerate(ids, start=1):
        if categories[category_id].position != position:
            categories[category_id].position = position
            _audit_category(db, actor, category_id, "order")
    db.commit()


def set_category_image(db: Session, actor: Actor, category_id: UUID, upload: bytes | None) -> None:
    """Without a file, the picture is taken out."""
    require(actor, Permission.EDIT_CATALOG)
    category = _category(db, category_id)
    old = category.image_id
    if upload is None:
        category.image_id = None
    else:
        photo = images.process(upload, max_side=CATEGORY_IMAGE_MAX_SIDE_PIXELS)
        category.image_id = uuid7()
        get_storage().save(category_image_key(category.image_id), photo.content)
    _audit_category(db, actor, category_id, "picture")
    db.commit()
    if old:
        get_storage().delete(category_image_key(old))


def create_category(db: Session, actor: Actor, data: CategoryIn) -> UUID:
    require(actor, Permission.EDIT_CATALOG)
    category = Category(
        name=data.name,
        slug=_free_slug(db, Category, data.name),
        requires_size_guide=data.requires_size_guide,
        position=(db.scalar(select(func.max(Category.position))) or 0) + 1,
    )
    db.add(category)
    db.flush()
    audit.record(
        db,
        action=CatalogAction.CATEGORY_CREATED,
        entity_type="category",
        entity_id=category.id,
        actor_id=actor.user_id,
        after=data.model_dump(),
    )
    db.commit()
    return category.id


def _check_category(db: Session, category_id: UUID | None) -> None:
    if category_id and not db.get(Category, category_id):
        raise not_found()


def _sku(db: Session, slug: str, values: list[str]) -> str:
    base = "-".join([slug, *(slugify(value) for value in values)]).upper()
    base = base[: MAX_SKU_LENGTH - 4]
    taken = set(db.scalars(select(Variant.sku).where(Variant.sku.like(f"{base}%"))))
    sku, number = base, 2
    while sku in taken:
        sku, number = f"{base}-{number}", number + 1
    return sku


def create_product(db: Session, actor: Actor, data: ProductIn) -> UUID:
    """One variant for each combination of option values, or a single one without options."""
    require(actor, Permission.EDIT_CATALOG)
    _check_category(db, data.category_id)
    product = Product(
        **data.model_dump(exclude={"options"}),
        description_text=rich_text.to_text(data.description),
        options=[option.model_dump() for option in data.options],
        slug=_free_slug(db, Product, data.name),
        status=ProductStatus.DRAFT,
    )
    db.add(product)
    db.flush()
    names = [option.name for option in data.options]
    for values in combine(*(option.values for option in data.options)):
        db.add(
            Variant(
                product_id=product.id,
                sku=_sku(db, product.slug, list(values)),
                option_values=dict(zip(names, values, strict=True)),
                barcode="",
                is_active=True,
            )
        )
        db.flush()
    audit.record(
        db,
        action=CatalogAction.PRODUCT_CREATED,
        entity_type=PRODUCT,
        entity_id=product.id,
        actor_id=actor.user_id,
        after={"name": product.name},
    )
    db.commit()
    return product.id


def _locked_product(db: Session, product_id: UUID) -> Product:
    """Locked, so publishing and editing the same product happen one at a time."""
    product = db.get(Product, product_id, with_for_update=True)
    if product is None:
        raise not_found()
    return product


def _variants(db: Session, product_id: UUID) -> list[Variant]:
    query = select(Variant).where(Variant.product_id == product_id).order_by(Variant.id)
    return list(db.scalars(query))


def _variant_of(db: Session, product_id: UUID, variant_id: UUID) -> Variant:
    variant = db.get(Variant, variant_id)
    if variant is None or variant.product_id != product_id:
        raise not_found()
    return variant


def image_key(product_id: UUID, image_id: UUID) -> str:
    return f"products/{product_id}/{image_id}.webp"


def _images(db: Session, product_id: UUID) -> list[ProductImage]:
    query = select(ProductImage).where(ProductImage.product_id == product_id)
    return list(db.scalars(query.order_by(ProductImage.id)))


def _colors(product: Product) -> list[str]:
    """Values of the colour option. None when the product has no such option."""
    for option in product.options:
        values = option["values"]
        if str(option["name"]).casefold() == COLOR_OPTION_NAME and isinstance(values, list):
            return [str(value) for value in values]
    return []


def _missing(db: Session, product: Product) -> list[MissingItem]:
    """docs/plan/08-emails-and-operations.md. Photos join this list with their upload."""
    category = db.get(Category, product.category_id) if product.category_id else None
    active = [variant for variant in _variants(db, product.id) if variant.is_active]
    ids = [variant.id for variant in active]
    checks = {
        MissingItem.CATEGORY: category is None,
        MissingItem.DESCRIPTION: not product.description,
        MissingItem.SIZE_GUIDE: bool(category and category.requires_size_guide)
        and not product.size_guide,
        MissingItem.ACTIVE_VARIANT: not active,
        MissingItem.PRICE: len(pricing.get_prices(db, ids)) < len(active),
        MissingItem.STOCK: len(inventory.get_levels(db, ids)) < len(active),
    }
    return [item for item, is_missing in checks.items() if is_missing]


def _keep_complete(db: Session, product: Product) -> None:
    """A published product can be edited, but not left incomplete."""
    db.flush()
    if product.status == ProductStatus.PUBLISHED and _missing(db, product):
        raise _conflict(ErrorCode.PRODUCT_INCOMPLETE, "The product would be incomplete")


def get_product(db: Session, actor: Actor, product_id: UUID) -> ProductOut:
    require(actor, Permission.ACCESS_BACKOFFICE)
    product = db.get(Product, product_id)
    if product is None:
        raise not_found()
    variants = _variants(db, product_id)
    ids = [variant.id for variant in variants]
    prices, stock = pricing.get_prices(db, ids), inventory.get_levels(db, ids)
    data: dict[str, Any] = {
        column: getattr(product, column)
        for column in ProductOut.model_fields
        if column not in {"variants", "images", "missing"}
    }
    return ProductOut(
        **data,
        variants=[
            VariantOut(
                price_cents=prices.get(variant.id),
                stock=stock.get(variant.id),
                **{
                    column: getattr(variant, column)
                    for column in VariantOut.model_fields
                    if column not in {"price_cents", "stock"}
                },
            )
            for variant in variants
        ],
        images=[
            ImageOut(
                id=image.id,
                key=image_key(product.id, image.id),
                color=image.color,
                width=image.width,
                height=image.height,
            )
            for image in _images(db, product_id)
        ],
        missing=_missing(db, product),
    )


def list_products(
    db: Session, actor: Actor, *, before: UUID | None
) -> tuple[list[ProductSummaryOut], bool]:
    """Newest first. The flag says whether there are older ones."""
    require(actor, Permission.ACCESS_BACKOFFICE)
    query = (
        select(Product, func.count(Variant.id))
        .join(Variant)
        .group_by(Product.id)
        .order_by(Product.id.desc())
        .limit(PAGE_SIZE + 1)
    )
    if before:
        query = query.where(Product.id < before)
    rows = db.execute(query).all()
    first: dict[UUID, str] = {}
    ids = [p.id for p, _ in rows]
    photos = select(ProductImage).where(ProductImage.product_id.in_(ids)).order_by(ProductImage.id)
    for photo in db.scalars(photos):
        first.setdefault(photo.product_id, image_key(photo.product_id, photo.id))
    items = [
        ProductSummaryOut(
            id=p.id,
            name=p.name,
            status=ProductStatus(p.status),
            variant_count=count,
            image_key=first.get(p.id),
        )
        for p, count in rows[:PAGE_SIZE]
    ]
    return items, len(rows) > PAGE_SIZE


def update_product(db: Session, actor: Actor, product_id: UUID, data: ProductDataIn) -> None:
    """The address (slug) stays the same, so links to the product keep working."""
    require(actor, Permission.EDIT_CATALOG)
    _check_category(db, data.category_id)
    product = _locked_product(db, product_id)
    values = data.model_dump()
    before = {key: getattr(product, key) for key in values}
    for key, value in values.items():
        setattr(product, key, value)
    product.description_text = rich_text.to_text(data.description)
    _keep_complete(db, product)
    changed = [key for key in values if before[key] != values[key]]
    if changed:
        audit.record(
            db,
            action=CatalogAction.PRODUCT_CHANGED,
            entity_type=PRODUCT,
            entity_id=product.id,
            actor_id=actor.user_id,
            after={"fields": changed},
        )
    db.commit()


def update_variant(
    db: Session, actor: Actor, product_id: UUID, variant_id: UUID, data: VariantIn
) -> None:
    require(actor, Permission.EDIT_CATALOG)
    product = _locked_product(db, product_id)
    variant = _variant_of(db, product_id, variant_id)
    values = data.model_dump(exclude={"price_cents"})
    changed = [key for key, value in values.items() if getattr(variant, key) != value]
    for key, value in values.items():
        setattr(variant, key, value)
    try:
        db.flush()
    except IntegrityError as error:
        raise _conflict(ErrorCode.DUPLICATE_SKU, "Another variant has this SKU") from error
    if data.price_cents is not None:
        pricing.set_price(db, actor, variant.id, data.price_cents)
    _keep_complete(db, product)
    if changed:
        audit.record(
            db,
            action=CatalogAction.VARIANT_CHANGED,
            entity_type=VARIANT,
            entity_id=variant.id,
            actor_id=actor.user_id,
            after={"fields": changed},
        )
    db.commit()


def move_stock(  # noqa: PLR0913
    db: Session,
    actor: Actor,
    product_id: UUID,
    variant_id: UUID,
    *,
    quantity: int,
    reason: MovementReason,
) -> None:
    _variant_of(db, product_id, variant_id)
    inventory.adjust(db, actor, variant_id, quantity=quantity, reason=reason)
    db.commit()


def set_status(db: Session, actor: Actor, product_id: UUID, status: ProductStatus) -> None:
    require(actor, Permission.EDIT_CATALOG)
    product = _locked_product(db, product_id)
    before = ProductStatus(product.status)
    if status == before:
        return
    if status not in TRANSITIONS[before]:
        raise _conflict(ErrorCode.INVALID_STATE, "This change of status is not allowed")
    product.status = status
    _keep_complete(db, product)
    audit.record(
        db,
        action=CatalogAction.PRODUCT_STATUS_CHANGED,
        entity_type=PRODUCT,
        entity_id=product.id,
        actor_id=actor.user_id,
        before={"status": before},
        after={"status": status},
    )
    db.commit()


def add_image(db: Session, actor: Actor, product_id: UUID, upload: bytes, color: str) -> UUID:
    require(actor, Permission.EDIT_CATALOG)
    product = _locked_product(db, product_id)
    if color and color not in _colors(product):
        raise not_found()
    if len(_images(db, product_id)) >= MAX_PRODUCT_PHOTOS:
        raise _conflict(ErrorCode.TOO_MANY_IMAGES, "The product has too many photos")
    photo = images.process(upload)
    image = ProductImage(
        id=uuid7(), product_id=product_id, color=color, width=photo.width, height=photo.height
    )
    db.add(image)
    audit.record(
        db,
        action=CatalogAction.PHOTO_ADDED,
        entity_type=PRODUCT,
        entity_id=product_id,
        actor_id=actor.user_id,
        after={"image_id": str(image.id), "color": color},
    )
    # Before the commit: a file without a row is harmless, a row without a file is not.
    get_storage().save(image_key(product_id, image.id), photo.content)
    db.commit()
    return image.id


def remove_image(db: Session, actor: Actor, product_id: UUID, image_id: UUID) -> None:
    require(actor, Permission.EDIT_CATALOG)
    _locked_product(db, product_id)
    image = db.get(ProductImage, image_id)
    if image is None or image.product_id != product_id:
        raise not_found()
    db.delete(image)
    audit.record(
        db,
        action=CatalogAction.PHOTO_REMOVED,
        entity_type=PRODUCT,
        entity_id=product_id,
        actor_id=actor.user_id,
        before={"image_id": str(image_id)},
    )
    db.commit()
    get_storage().delete(image_key(product_id, image_id))


def images_of(db: Session, product_ids: list[UUID]) -> dict[UUID, list[ProductImage]]:
    """The photos of each product, oldest first."""
    query = select(ProductImage).where(ProductImage.product_id.in_(product_ids))
    found: dict[UUID, list[ProductImage]] = {}
    for image in db.scalars(query.order_by(ProductImage.id)):
        found.setdefault(image.product_id, []).append(image)
    return found


def sellable_variants_of(
    db: Session, condition: ColumnElement[bool]
) -> dict[UUID, list[SellableVariant]]:
    """Active variants with a price, of published products, grouped by product."""
    query = (
        select(Variant, Product)
        .join(Product)
        .where(condition, Variant.is_active, Product.status == ProductStatus.PUBLISHED)
        .order_by(Variant.id)
    )
    rows = db.execute(query).all()
    ids = [variant.id for variant, _ in rows]
    offers = pricing.get_offers(db, [Priced(v.id, p.id, p.category_id) for v, p in rows])
    stock = inventory.get_available(db, ids)
    photos = images_of(db, list({product.id for _, product in rows}))
    found: dict[UUID, list[SellableVariant]] = {}
    for variant, product in rows:
        if variant.id not in offers:
            continue
        mine = photos.get(product.id, [])
        # The photo of its colour, or else the first one.
        colored = [p for p in mine if p.color in variant.option_values.values()]
        photo = next(iter(colored or mine), None)
        found.setdefault(product.id, []).append(
            SellableVariant(
                id=variant.id,
                product_name=product.name,
                product_slug=product.slug,
                option_values=variant.option_values,
                price_cents=offers[variant.id].price_cents,
                original_price_cents=offers[variant.id].original_cents,
                stock=stock.get(variant.id, 0),
                image_key=image_key(product.id, photo.id) if photo else None,
            )
        )
    return found


def get_sellable_variants(db: Session, variant_ids: list[UUID]) -> dict[UUID, SellableVariant]:
    """Those of the given variants that can be offered now."""
    grouped = sellable_variants_of(db, Variant.id.in_(variant_ids))
    return {variant.id: variant for variants in grouped.values() for variant in variants}


def low_stock(db: Session, actor: Actor) -> list[LowStockOut]:
    """What is on sale and running out, the emptiest first."""
    require(actor, Permission.ACCESS_BACKOFFICE)
    query = (
        select(Variant, Product)
        .join(Product)
        .where(Variant.is_active, Product.status == ProductStatus.PUBLISHED)
        .order_by(Product.name, Variant.id)
    )
    rows = db.execute(query).all()
    stock = inventory.get_available(db, [variant.id for variant, _ in rows])
    low = [
        LowStockOut(
            product_id=product.id,
            product_name=product.name,
            option_values=variant.option_values,
            available=stock.get(variant.id, 0),
        )
        for variant, product in rows
        if stock.get(variant.id, 0) <= LOW_STOCK_THRESHOLD
    ]
    return sorted(low, key=lambda item: item.available)[:LOW_STOCK_LIMIT]


def exchange_choices(db: Session, variant_id: UUID) -> list[VariantChoice]:
    """The other variants of the same product, at the same price and with stock."""
    old = db.get(Variant, variant_id)
    if old is None:
        return []
    others = [v for v in _variants(db, old.product_id) if v.is_active and v.id != old.id]
    ids = [v.id for v in others]
    prices = pricing.get_prices(db, [old.id, *ids])
    stock = inventory.get_available(db, ids)
    return [
        VariantChoice(id=v.id, option_values=v.option_values, available=stock[v.id])
        for v in others
        if stock.get(v.id) and prices.get(v.id) == prices.get(old.id)
    ]


def create_promotion(db: Session, actor: Actor, data: PromotionIn) -> UUID:
    """Here because only the catalogue knows whether the product or category exists."""
    model = Product if data.scope == PromotionScope.PRODUCT else Category
    if db.get(model, data.target_id) is None:
        raise not_found()
    return pricing.create_promotion(db, actor, data)
