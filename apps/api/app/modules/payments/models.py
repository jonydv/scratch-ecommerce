from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class Payment(TableWithId):
    """How an order is being charged. Only the provider's API changes its status."""

    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount_cents > 0", name="amount_positive"),)

    order_id: Mapped[UUID] = mapped_column(unique=True)
    provider: Mapped[str]
    provider_payment_id: Mapped[str | None] = mapped_column(unique=True)
    status: Mapped[str]
    amount_cents: Mapped[int]
    currency: Mapped[str]
    # What arrived so far. It can differ from the amount.
    received_cents: Mapped[int] = mapped_column(default=0)
    cvu: Mapped[str] = mapped_column(default="")
    alias: Mapped[str] = mapped_column(default="")
    expires_at: Mapped[datetime]
    checked_at: Mapped[datetime | None]
