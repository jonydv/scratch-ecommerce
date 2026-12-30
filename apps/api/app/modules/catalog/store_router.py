"""The catalogue of the store. No session: anyone can read it."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies import Db
from app.modules.catalog import store
from app.modules.catalog.constants import MAX_SEARCH_LENGTH
from app.modules.catalog.schemas import StoreCategoryOut, StoreProductOut, StoreProductPageOut

router = APIRouter(prefix="/store", tags=["store"])


@router.get("/categories")
def list_categories(db: Db) -> list[StoreCategoryOut]:
    return store.list_categories(db)


@router.get("/products")
def list_products(
    db: Db,
    category: str | None = None,
    q: Annotated[str, Query(max_length=MAX_SEARCH_LENGTH)] = "",
    before: UUID | None = None,
    featured: bool = False,
) -> StoreProductPageOut:
    items, cursor = store.list_products(
        db, category=category, text=q, before=before, featured=featured
    )
    return StoreProductPageOut(items=items, next_cursor=cursor)


@router.get("/products/{slug}")
def read_product(slug: str, db: Db) -> StoreProductOut:
    return store.get_product(db, slug)
