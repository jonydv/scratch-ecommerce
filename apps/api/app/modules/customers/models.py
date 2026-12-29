from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class Customer(TableWithId):
    __tablename__ = "customers"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    full_name: Mapped[str]
