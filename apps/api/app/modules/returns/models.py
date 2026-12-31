from datetime import date
from uuid import UUID

from sqlalchemy import Index, text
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
