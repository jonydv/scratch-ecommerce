from enum import StrEnum


class ProductSort(StrEnum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"


class ProductStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class MissingItem(StrEnum):
    """What a product still needs before it can be published."""

    CATEGORY = "category"
    DESCRIPTION = "description"
    SIZE_GUIDE = "size_guide"
    ACTIVE_VARIANT = "active_variant"
    PRICE = "price"
    STOCK = "stock"


class CatalogAction(StrEnum):
    CATEGORY_CREATED = "category.created"
    CATEGORY_CHANGED = "category.changed"
    PRODUCT_CREATED = "product.created"
    PRODUCT_CHANGED = "product.changed"
    PRODUCT_STATUS_CHANGED = "product.status_changed"
    VARIANT_CHANGED = "variant.changed"
    PHOTO_ADDED = "product.photo_added"
    PHOTO_REMOVED = "product.photo_removed"
