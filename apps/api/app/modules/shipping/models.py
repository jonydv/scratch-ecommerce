from datetime import date
from uuid import UUID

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


class DeliveryAttempt(TableWithId):
    """Each visit to an address, and the proof of who received the order."""

    __tablename__ = "delivery_attempts"

    order_id: Mapped[UUID] = mapped_column(index=True)
    delivered: Mapped[bool]
    # Personal data: only here, never in the audit log, events or logs.
    receiver_name: Mapped[str]
    receiver_document: Mapped[str]
    actor_id: Mapped[UUID]
