"""Audit entries, and the events that other modules react to."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from functools import partial
from typing import Any
from uuid import UUID

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.database import get_session_factory
from app.core.permissions import Actor, Permission, require
from app.core.tasks import get_task_queue
from app.core.tracing import current_trace_id
from app.modules.audit.enums import ActorType
from app.modules.audit.models import AuditLog, OutboxEvent

PENDING_KEY = "pending_events"
PAGE_SIZE = 50
# Younger events may still be in the queue.
RETRY_AFTER = timedelta(minutes=5)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Event:
    id: UUID
    type: str
    payload: dict[str, Any]


Handler = Callable[[Session, Event], None]

_handlers: dict[str, Handler] = {}


def subscribe(event_type: str, handler: Handler) -> None:
    _handlers[event_type] = handler


def record(  # noqa: PLR0913
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: UUID,
    actor_id: UUID | None = None,
    actor_type: ActorType = ActorType.PERSON,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before=before,
            after=after,
            trace_id=current_trace_id(),
        )
    )


def list_entries(db: Session, actor: Actor, *, before: UUID | None) -> tuple[list[AuditLog], bool]:
    """Newest first. The flag says whether there are older ones."""
    require(actor, Permission.VIEW_AUDIT)
    query = select(AuditLog).order_by(AuditLog.id.desc()).limit(PAGE_SIZE + 1)
    if before:
        query = query.where(AuditLog.id < before)
    entries = list(db.scalars(query))
    return entries[:PAGE_SIZE], len(entries) > PAGE_SIZE


def publish(db: Session, event_type: str, payload: dict[str, Any]) -> None:
    """The event is saved with the caller's transaction and queued only if it commits.

    Payloads carry identifiers, never personal data or secrets.
    """
    row = OutboxEvent(type=event_type, payload=payload)
    db.add(row)
    db.info.setdefault(PENDING_KEY, []).append(row)


def retry_pending(older_than: timedelta = RETRY_AFTER) -> tuple[int, int]:
    """Handles events left behind. Returns how many succeeded and how many failed."""
    with get_session_factory()() as db:
        query = (
            select(OutboxEvent.id)
            .where(
                OutboxEvent.processed_at.is_(None), OutboxEvent.created_at <= utc_now() - older_than
            )
            .order_by(OutboxEvent.id)
        )
        ids = list(db.scalars(query))
    failed = 0
    for event_id in ids:
        try:
            process(event_id)
        except Exception:
            logger.exception("Event could not be handled, event_id=%s", event_id)
            failed += 1
    return len(ids) - failed, failed


def process(event_id: UUID) -> None:
    """Runs the handler once. Safe to repeat: a processed event is skipped."""
    with get_session_factory()() as db:
        row = db.get(OutboxEvent, event_id, with_for_update=True)
        if row is None or row.processed_at is not None:
            return
        handler = _handlers.get(row.type)
        if handler:
            handler(db, Event(id=row.id, type=row.type, payload=row.payload))
        row.processed_at = utc_now()
        db.commit()


@event.listens_for(Session, "after_commit")
def _enqueue_committed_events(db: Session) -> None:
    for row in db.info.pop(PENDING_KEY, []):
        try:
            get_task_queue().enqueue(row.id, partial(process, row.id))
        except Exception:
            # The change is already saved: the scheduled retry picks the event up.
            logger.exception("Event could not be queued, event_id=%s", row.id)


@event.listens_for(Session, "after_rollback")
def _discard_events(db: Session) -> None:
    db.info.pop(PENDING_KEY, None)
