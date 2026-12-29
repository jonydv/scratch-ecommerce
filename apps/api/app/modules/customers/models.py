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
