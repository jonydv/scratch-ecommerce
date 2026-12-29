from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import Base, TableWithId


class Price(Base):
    """The price in force. Money is integer cents with its currency."""

    __tablename__ = "prices"
    __table_args__ = (CheckConstraint("amount_cents > 0", name="positive"),)

    variant_id: Mapped[UUID] = mapped_column(primary_key=True)
    amount_cents: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str]
    updated_at: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)


class PriceHistory(TableWithId):
    """Every price that was charged. A struck-through price can only come from here."""

    __tablename__ = "price_history"

    variant_id: Mapped[UUID] = mapped_column(index=True)
    amount_cents: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str]
