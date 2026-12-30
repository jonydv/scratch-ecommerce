from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class WaitingListEntry(TableWithId):
    """Someone who asked to be told when the store opens."""

    __tablename__ = "waiting_list"

    email: Mapped[str] = mapped_column(unique=True)
    consent_version: Mapped[str]


class Customer(TableWithId):
    __tablename__ = "customers"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    full_name: Mapped[str]


class Address(TableWithId):
    """Where a customer receives orders. Orders will keep their own copy."""

    __tablename__ = "addresses"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    locality_id: Mapped[UUID]
    street: Mapped[str]
    # Many houses have none, so the reference is what finds them.
    number: Mapped[str]
    reference: Mapped[str]
    phone: Mapped[str]
    # Marked on a map, when the customer wants to. Both or neither.
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
