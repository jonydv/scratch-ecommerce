"""HTTP for the catalogue of the backoffice."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentStaff, Db
from app.modules.catalog import service
from app.modules.catalog.schemas import (
    CategoryIn,
    CategoryOut,
    CreatedOut,
    ProductDataIn,
    ProductIn,
    ProductOut,
    ProductPageOut,
    StatusIn,
    StockMovementIn,
    VariantIn,
)

router = APIRouter(prefix="/staff", tags=["catalog"])

VARIANT_PATH = "/products/{product_id}/variants/{variant_id}"


@router.get("/categories")
def list_categories(db: Db, current: CurrentStaff) -> list[CategoryOut]:
    categories = service.list_categories(db, current.actor)
    return [CategoryOut.model_validate(c, from_attributes=True) for c in categories]


@router.post("/categories", status_code=HTTPStatus.CREATED)
def create_category(body: CategoryIn, db: Db, current: CurrentStaff) -> CreatedOut:
    return CreatedOut(id=service.create_category(db, current.actor, body))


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
