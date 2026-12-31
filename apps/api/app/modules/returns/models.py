from datetime import date
from uuid import UUID

from sqlalchemy import Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class ReturnRequest(TableWithId):
    """A customer who takes a purchase back, from the request to the refund."""

    __tablename__ = "return_requests"
    __table_args__ = (
        Index(
            "uq_return_requests_open_order",
            "order_id",
            unique=True,
            postgresql_where=text("status <> 'closed'"),
        ),
    )

    number: Mapped[str] = mapped_column(unique=True)
    order_id: Mapped[UUID] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(index=True)
    reason: Mapped[str]
    pickup_date: Mapped[date | None]
    damaged: Mapped[bool | None]
    inspection_note: Mapped[str] = mapped_column(default="")
    closing_note: Mapped[str] = mapped_column(default="")
    refunded_cents: Mapped[int | None]
    refund_note: Mapped[str] = mapped_column(default="")


class Exchange(TableWithId):
    """One article of a delivered order changed for another variant at the same price."""

    __tablename__ = "exchanges"
    __table_args__ = (
        Index(
            "uq_exchanges_open_order",
            "order_id",
            unique=True,
            postgresql_where=text("status IN ('scheduled', 'handed_over')"),
        ),
    )

    order_id: Mapped[UUID] = mapped_column(index=True)
    order_item_id: Mapped[UUID]
    # Known once handed over: what comes back to the store.
    old_variant_id: Mapped[UUID | None]
    new_variant_id: Mapped[UUID]
    product_name: Mapped[str]
    old_option_values: Mapped[dict[str, str]] = mapped_column(JSONB)
    new_option_values: Mapped[dict[str, str]] = mapped_column(JSONB)
    quantity: Mapped[int]
    status: Mapped[str] = mapped_column(index=True)
    visit_date: Mapped[date | None]
    damaged: Mapped[bool | None]
    inspection_note: Mapped[str] = mapped_column(default="")
    closing_note: Mapped[str] = mapped_column(default="")
