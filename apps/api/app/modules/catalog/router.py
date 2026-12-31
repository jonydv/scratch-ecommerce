"""HTTP for the catalogue of the backoffice."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, UploadFile

from app.core.images import MAX_UPLOAD_BYTES
from app.dependencies import CurrentStaff, Db
from app.modules.catalog import service
from app.modules.catalog.schemas import (
    CategoryIn,
    CategoryOrderIn,
    CategoryOut,
    CreatedOut,
    LowStockOut,
    ProductDataIn,
    ProductIn,
    ProductOut,
    ProductPageOut,
    StatusIn,
    StockMovementIn,
    VariantIn,
)
from app.modules.pricing import service as pricing
from app.modules.pricing.schemas import PromotionIn, PromotionOut

router = APIRouter(prefix="/staff", tags=["catalog"])

VARIANT_PATH = "/products/{product_id}/variants/{variant_id}"


@router.get("/categories")
def list_categories(db: Db, current: CurrentStaff) -> list[CategoryOut]:
    categories = service.list_categories(db, current.actor)
    return [CategoryOut.model_validate(c, from_attributes=True) for c in categories]


@router.post("/categories", status_code=HTTPStatus.CREATED)
def create_category(body: CategoryIn, db: Db, current: CurrentStaff) -> CreatedOut:
    return CreatedOut(id=service.create_category(db, current.actor, body))


@router.get("/stock-alerts")
def list_low_stock(db: Db, current: CurrentStaff) -> list[LowStockOut]:
    return service.low_stock(db, current.actor)


@router.get("/products")
def list_products(db: Db, current: CurrentStaff, before: UUID | None = None) -> ProductPageOut:
    items, has_more = service.list_products(db, current.actor, before=before)
    return ProductPageOut(items=items, next_cursor=items[-1].id if has_more else None)


@router.post("/products", status_code=HTTPStatus.CREATED)
def create_product(body: ProductIn, db: Db, current: CurrentStaff) -> CreatedOut:
    return CreatedOut(id=service.create_product(db, current.actor, body))


@router.get("/products/{product_id}")
def read_product(product_id: UUID, db: Db, current: CurrentStaff) -> ProductOut:
    return service.get_product(db, current.actor, product_id)


@router.put("/products/{product_id}", status_code=HTTPStatus.NO_CONTENT)
def update_product(product_id: UUID, body: ProductDataIn, db: Db, current: CurrentStaff) -> None:
    service.update_product(db, current.actor, product_id, body)


@router.put("/products/{product_id}/status", status_code=HTTPStatus.NO_CONTENT)
def set_status(product_id: UUID, body: StatusIn, db: Db, current: CurrentStaff) -> None:
    service.set_status(db, current.actor, product_id, body.status)


@router.put(VARIANT_PATH, status_code=HTTPStatus.NO_CONTENT)
def update_variant(
    product_id: UUID, variant_id: UUID, body: VariantIn, db: Db, current: CurrentStaff
) -> None:
    service.update_variant(db, current.actor, product_id, variant_id, body)


@router.post(f"{VARIANT_PATH}/stock-movements", status_code=HTTPStatus.NO_CONTENT)
def move_stock(
    product_id: UUID, variant_id: UUID, body: StockMovementIn, db: Db, current: CurrentStaff
) -> None:
    service.move_stock(
        db, current.actor, product_id, variant_id, quantity=body.quantity, reason=body.reason
    )


@router.post("/products/{product_id}/images", status_code=HTTPStatus.CREATED)
def add_image(
    product_id: UUID,
    file: UploadFile,
    db: Db,
    current: CurrentStaff,
    color: Annotated[str, Form()] = "",
) -> CreatedOut:
    # One byte over the limit is enough to know that it is too big.
    upload = file.file.read(MAX_UPLOAD_BYTES + 1)
    return CreatedOut(id=service.add_image(db, current.actor, product_id, upload, color))


@router.delete("/products/{product_id}/images/{image_id}", status_code=HTTPStatus.NO_CONTENT)
def remove_image(product_id: UUID, image_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.remove_image(db, current.actor, product_id, image_id)


@router.get("/promotions")
def list_promotions(db: Db, current: CurrentStaff) -> list[PromotionOut]:
    return pricing.list_promotions(db, current.actor)


@router.post("/promotions", status_code=HTTPStatus.CREATED)
def create_promotion(body: PromotionIn, db: Db, current: CurrentStaff) -> CreatedOut:
    return CreatedOut(id=service.create_promotion(db, current.actor, body))


@router.post("/promotions/{promotion_id}/end", status_code=HTTPStatus.NO_CONTENT)
def end_promotion(promotion_id: UUID, db: Db, current: CurrentStaff) -> None:
    pricing.end_promotion(db, current.actor, promotion_id)


@router.put("/categories/order", status_code=HTTPStatus.NO_CONTENT)
def reorder_categories(body: CategoryOrderIn, db: Db, current: CurrentStaff) -> None:
    service.reorder_categories(db, current.actor, body.ids)


@router.post("/categories/{category_id}/up", status_code=HTTPStatus.NO_CONTENT)
def move_category_up(category_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.move_category_up(db, current.actor, category_id)


@router.put("/categories/{category_id}/image", status_code=HTTPStatus.NO_CONTENT)
def set_category_image(category_id: UUID, file: UploadFile, db: Db, current: CurrentStaff) -> None:
    upload = file.file.read(MAX_UPLOAD_BYTES + 1)
    service.set_category_image(db, current.actor, category_id, upload)


@router.delete("/categories/{category_id}/image", status_code=HTTPStatus.NO_CONTENT)
def remove_category_image(category_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.set_category_image(db, current.actor, category_id, None)
