from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.modules.audit.enums import ActorType


class AuditEntryOut(BaseModel):
    id: UUID
    created_at: datetime
    actor_type: ActorType
    actor_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    trace_id: str | None


class AuditPageOut(BaseModel):
    items: list[AuditEntryOut]
    next_cursor: UUID | None
