from datetime import datetime
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped

from app.core.database import TableWithId


class EmailMessage(TableWithId):
    """What was sent and how it went. The address is looked up when sending."""

    __tablename__ = "email_messages"
    # One event never sends the same email twice.
    __table_args__ = (UniqueConstraint("event_id", "template"),)

    event_id: Mapped[UUID]
    # Empty for someone who bought without an account.
    user_id: Mapped[UUID | None]
    template: Mapped[str]
    status: Mapped[str]
    sent_at: Mapped[datetime | None]
