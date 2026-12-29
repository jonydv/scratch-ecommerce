from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import TableWithId


class AuditLog(TableWithId):
    """Who changed what. The database rejects updates and deletes on this table."""

    __tablename__ = "audit_log"

    actor_type: Mapped[str]
    actor_id: Mapped[UUID | None]
    action: Mapped[str]
    entity_type: Mapped[str]
    entity_id: Mapped[UUID] = mapped_column(index=True)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    trace_id: Mapped[str | None]


class OutboxEvent(TableWithId):
    """Written in the same transaction as the change, and handled afterwards."""

    __tablename__ = "outbox_events"

    type: Mapped[str]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    processed_at: Mapped[datetime | None] = mapped_column(index=True)
