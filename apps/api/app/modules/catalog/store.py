"""What anyone can see: published products, with their price and whether there is stock."""

from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.modules.catalog.constants import STORE_PAGE_SIZE
from app.modules.catalog.enums import ProductStatus
from app.modules.catalog.models import Category, Product, Variant
from app.modules.catalog.schemas import (
    OptionOut,
    StoreCategoryOut,
    StoreImageOut,
    StoreProductOut,
    StoreProductSummaryOut,
    StoreVariantOut,
)
from app.modules.catalog.service import (
    category_image_key,
    image_key,
    images_of,
    not_found,
    ordered_categories,
    sellable_variants_of,
)


def _category_out(category: Category) -> StoreCategoryOut:
    return StoreCategoryOut(
        name=category.name,
        slug=category.slug,
        image_key=category_image_key(category.image_id) if category.image_id else None,
    )


def list_categories(db: Session) -> list[StoreCategoryOut]:
    """Only those with something to show."""
    published = select(Product.category_id).where(Product.status == ProductStatus.PUBLISHED)
    query = ordered_categories().where(Category.id.in_(published))
    return [_category_out(c) for c in db.scalars(query)]


def _matching(query: Select[Any], text: str) -> Select[Any]:
    """Every word has to appear, with or without accents."""
    for word in text.split():
        escaped = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = func.unaccent(f"%{escaped}%")
        columns = (Product.name, Product.brand, Product.description)
        query = query.where(or_(*(func.unaccent(column).ilike(pattern) for column in columns)))
    return query


def list_products(
    db: Session, *, category: str | None, text: str, before: UUID | None, featured: bool = False
) -> tuple[list[StoreProductSummaryOut], UUID | None]:
    """Newest first, with the cursor of the next page."""
    query = select(Product).where(Product.status == ProductStatus.PUBLISHED)
    if category:
        query = query.join(Category).where(Category.slug == category)
    if featured:
        query = query.where(Product.is_featured)
    query = _matching(query, text).order_by(Product.id.desc())
    if before:
        query = query.where(Product.id < before)
    products = list(db.scalars(query.limit(STORE_PAGE_SIZE + 1)))
    page = products[:STORE_PAGE_SIZE]
    ids = [p.id for p in page]
    by_product = sellable_variants_of(db, Variant.product_id.in_(ids))
    photos = images_of(db, ids)
    items = []
    for product in page:
        variants = by_product.get(product.id)
        if not variants:
            continue
        prices = {v.price_cents for v in variants}
        cheapest = min(variants, key=lambda v: v.price_cents)
        first = photos.get(product.id)
        items.append(
            StoreProductSummaryOut(
                id=product.id,
                name=product.name,
                slug=product.slug,
                price_cents=cheapest.price_cents,
                original_price_cents=cheapest.original_price_cents,
                price_varies=len(prices) > 1,
                image_key=image_key(product.id, first[0].id) if first else None,
                available=any(v.stock > 0 for v in variants),
            )
        )
    return items, page[-1].id if len(products) > STORE_PAGE_SIZE else None


def get_product(db: Session, slug: str) -> StoreProductOut:
    query = select(Product).where(Product.slug == slug, Product.status == ProductStatus.PUBLISHED)
    product = db.scalar(query)
    if product is None:
        raise not_found()
    category = db.get(Category, product.category_id) if product.category_id else None
    variants = sellable_variants_of(db, Variant.product_id == product.id).get(product.id, [])
    return StoreProductOut(
        id=product.id,
        name=product.name,
        slug=product.slug,
        description=product.description,
        brand=product.brand,
        category=_category_out(category) if category else None,
        size_guide=product.size_guide,
        options=[OptionOut.model_validate(option) for option in product.options],
        variants=[
            StoreVariantOut(
                id=v.id,
                option_values=v.option_values,
                price_cents=v.price_cents,
                original_price_cents=v.original_price_cents,
                available=v.stock > 0,
            )
            for v in variants
        ],
        images=[
            StoreImageOut(
                key=image_key(product.id, photo.id),
                color=photo.color,
                width=photo.width,
                height=photo.height,
            )
            for photo in images_of(db, [product.id]).get(product.id, [])
        ],
    )
