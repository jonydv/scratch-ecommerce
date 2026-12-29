"""HTTP for reading the audit log. There is no way to change it."""

from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentStaff, Db
from app.modules.audit import service
from app.modules.audit.schemas import AuditEntryOut, AuditPageOut

router = APIRouter(prefix="/staff", tags=["staff"])


@router.get("/audit-entries")
def list_audit_entries(db: Db, current: CurrentStaff, before: UUID | None = None) -> AuditPageOut:
    entries, has_more = service.list_entries(db, current.actor, before=before)
    return AuditPageOut(
        items=[AuditEntryOut.model_validate(entry, from_attributes=True) for entry in entries],
        next_cursor=entries[-1].id if has_more else None,
    )
