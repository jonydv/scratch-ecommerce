"""HTTP for the cart. The token travels in a header and lives in a cookie of the web app."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header

from app.dependencies import Db
from app.modules.cart import service
from app.modules.cart.schemas import CartAddIn, CartOut, CartQuantityIn, CartTokenOut

CART_HEADER = "x-cart-token"

router = APIRouter(prefix="/cart", tags=["cart"])

Token = Annotated[str, Header(alias=CART_HEADER)]


@router.get("")
def read_cart(db: Db, token: Token = "") -> CartOut:
    return service.view(db, token)


@router.post("/items")
def add_item(body: CartAddIn, db: Db, token: Token = "") -> CartTokenOut:
    return CartTokenOut(token=service.add(db, token, body.variant_id, body.quantity))


@router.put("/items/{variant_id}", status_code=HTTPStatus.NO_CONTENT)
def set_quantity(variant_id: UUID, body: CartQuantityIn, db: Db, token: Token = "") -> None:
    service.set_quantity(db, token, variant_id, body.quantity)
