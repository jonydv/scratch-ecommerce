from datetime import date, datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class Order(TableWithId):
    """Keeps its own copy of everything, so later changes do not rewrite past sales."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("shipping_cents >= 0", name="shipping_not_negative"),
        CheckConstraint("total_cents = subtotal_cents + shipping_cents", name="total_adds_up"),
    )

    number: Mapped[str] = mapped_column(unique=True)
    # Sent by the form, so that sending it twice makes one order.
    idempotency_key: Mapped[UUID] = mapped_column(unique=True)
    status: Mapped[str] = mapped_column(index=True)
    user_id: Mapped[UUID | None] = mapped_column(index=True)
    email: Mapped[str] = mapped_column(index=True)
    full_name: Mapped[str]
    phone: Mapped[str]
    locality_id: Mapped[UUID]
    locality_name: Mapped[str]
    street: Mapped[str]
    street_number: Mapped[str]
    reference: Mapped[str]
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    # For whoever buys while on holiday: the last day they are around.
    available_until: Mapped[date | None]
    delivery_date: Mapped[date]
    subtotal_cents: Mapped[int]
    shipping_cents: Mapped[int]
    total_cents: Mapped[int]
    currency: Mapped[str]
    expires_at: Mapped[datetime]
    # The customer took the purchase back: it is not prepared, sent or handed over.
    withdrawn_at: Mapped[datetime | None]


class OrderItem(TableWithId):
    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="positive"),)

    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id"), index=True)
    variant_id: Mapped[UUID]
    product_name: Mapped[str]
    option_values: Mapped[dict[str, str]] = mapped_column(JSONB)
    unit_price_cents: Mapped[int]
    quantity: Mapped[int]


class OrderHistory(TableWithId):
    """Each change of state. Rows are only added."""

    __tablename__ = "order_events"

    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id"), index=True)
    status: Mapped[str]
    actor_id: Mapped[UUID | None]
    reason: Mapped[str]
