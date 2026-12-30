from datetime import date

from sqlalchemy import CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class Locality(TableWithId):
    """Where the store delivers. The fee is per locality, not per postal code."""

    __tablename__ = "localities"
    __table_args__ = (CheckConstraint("fee_cents >= 0", name="fee_not_negative"),)

    name: Mapped[str] = mapped_column(unique=True)
    zone: Mapped[str]
    # 0 is Monday.
    weekdays: Mapped[list[int]] = mapped_column(JSONB)
    # Empty until someone decides it.
    fee_cents: Mapped[int | None]
    # Delivery is free from this subtotal. Empty: never.
    free_from_cents: Mapped[int | None]
    is_active: Mapped[bool]
    position: Mapped[int]


class DeliveryClosure(TableWithId):
    """A day without any delivery, such as a holiday."""

    __tablename__ = "delivery_closures"

    day: Mapped[date] = mapped_column(unique=True)
    note: Mapped[str]
