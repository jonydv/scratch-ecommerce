from uuid import UUID

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TableWithId


class StockLevel(Base):
    """The balance of the movements, kept in the same transaction."""

    __tablename__ = "stock_levels"
    __table_args__ = (CheckConstraint("on_hand >= 0", name="not_negative"),)

    variant_id: Mapped[UUID] = mapped_column(primary_key=True)
    on_hand: Mapped[int] = mapped_column(default=0)


class StockMovement(TableWithId):
    """Stock is never edited: each change is a new row with a reason and an author."""

    __tablename__ = "stock_movements"

    variant_id: Mapped[UUID] = mapped_column(index=True)
    quantity: Mapped[int]
    reason: Mapped[str]
    actor_id: Mapped[UUID]
