"""The cart. Prices and stock are read again every time: a cart reserves nothing."""

import secrets
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.crypto import keyed_digest
from app.core.errors import AppError, ErrorCode
from app.modules.cart.constants import MAX_LINES, MAX_UNITS_PER_LINE, TOKEN_BYTES
from app.modules.cart.models import Cart, CartItem
from app.modules.cart.schemas import CartLineOut, CartOut
from app.modules.catalog import service as catalog


def _digest(token: str) -> str:
    return keyed_digest(f"cart:{token}")


def _find(db: Session, token: str) -> Cart | None:
    if not token:
        return None
    query = select(Cart).where(Cart.token_digest == _digest(token)).with_for_update()
    return db.scalar(query)


def _items(db: Session, cart: Cart) -> list[CartItem]:
    query = select(CartItem).where(CartItem.cart_id == cart.id).order_by(CartItem.id)
    return list(db.scalars(query))


def _check_stock(db: Session, variant_id: UUID, quantity: int) -> None:
    variant = catalog.get_sellable_variants(db, [variant_id]).get(variant_id)
    if variant is None:
        raise AppError(ErrorCode.NOT_FOUND, "Not on sale", HTTPStatus.NOT_FOUND)
    if quantity > min(variant.stock, MAX_UNITS_PER_LINE):
        raise AppError(ErrorCode.INSUFFICIENT_STOCK, "Not enough stock", HTTPStatus.CONFLICT)


def add(db: Session, token: str, variant_id: UUID, quantity: int) -> str:
    """Adds units and returns the token, a new one when there was no cart."""
    cart = _find(db, token)
    if cart is None:
        token = secrets.token_urlsafe(TOKEN_BYTES)
        cart = Cart(token_digest=_digest(token))
        db.add(cart)
        db.flush()
    items = _items(db, cart)
    item = next((i for i in items if i.variant_id == variant_id), None)
    total = quantity + (item.quantity if item else 0)
    _check_stock(db, variant_id, total)
    if item:
        item.quantity = total
    elif len(items) < MAX_LINES:
        db.add(CartItem(cart_id=cart.id, variant_id=variant_id, quantity=total))
    else:
        raise AppError(ErrorCode.CART_FULL, "Too many lines", HTTPStatus.CONFLICT)
    cart.updated_at = utc_now()
    db.commit()
    return token


def set_quantity(db: Session, token: str, variant_id: UUID, quantity: int) -> None:
    cart = _find(db, token)
    if cart is None:
        return
    mine = (CartItem.cart_id == cart.id) & (CartItem.variant_id == variant_id)
    item = db.scalar(select(CartItem).where(mine))
    if item is None:
        return
    if quantity == 0:
        db.execute(delete(CartItem).where(mine))
    else:
        # Taking units out is always possible, even when there is less stock than before.
        if quantity > item.quantity:
            _check_stock(db, variant_id, quantity)
        item.quantity = quantity
    cart.updated_at = utc_now()
    db.commit()


def view(db: Session, token: str) -> CartOut:
    cart = _find(db, token)
    items = _items(db, cart) if cart else []
    variants = catalog.get_sellable_variants(db, [item.variant_id for item in items])
    lines = []
    for item in items:
        variant = variants.get(item.variant_id)
        if variant is None:
            continue
        lines.append(
            CartLineOut(
                variant_id=variant.id,
                product_name=variant.product_name,
                product_slug=variant.product_slug,
                option_values=variant.option_values,
                image_key=variant.image_key,
                quantity=item.quantity,
                unit_price_cents=variant.price_cents,
                total_cents=variant.price_cents * item.quantity,
                available=item.quantity <= variant.stock,
            )
        )
    return CartOut(
        lines=lines,
        subtotal_cents=sum(line.total_cents for line in lines if line.available),
        removed=len(items) - len(lines),
    )


def empty(db: Session, token: str) -> None:
    """Once it became an order. Saved with the caller's transaction."""
    cart = _find(db, token)
    if cart:
        db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
