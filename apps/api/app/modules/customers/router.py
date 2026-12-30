"""HTTP for the waiting list and the addresses of a customer."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter

from app.dependencies import Current, CurrentStaff, Db
from app.modules.customers import service
from app.modules.customers.schemas import (
    AddressIn,
    AddressOut,
    WaitingListEntryOut,
    WaitingListIn,
    WaitingListPageOut,
)

router = APIRouter(tags=["waiting-list"])


@router.post("/waiting-list", status_code=HTTPStatus.ACCEPTED)
def join(body: WaitingListIn, db: Db) -> None:
    service.join_waiting_list(db, body.email)


@router.get("/staff/waiting-list")
def list_entries(db: Db, current: CurrentStaff, before: UUID | None = None) -> WaitingListPageOut:
    entries, total, has_more = service.list_waiting(db, current.actor, before=before)
    return WaitingListPageOut(
        items=[WaitingListEntryOut.model_validate(e, from_attributes=True) for e in entries],
        total=total,
        next_cursor=entries[-1].id if has_more else None,
    )


@router.delete("/staff/waiting-list/{entry_id}", status_code=HTTPStatus.NO_CONTENT)
def remove(entry_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.remove_from_waiting_list(db, current.actor, entry_id)


@router.get("/users/me/addresses", tags=["addresses"])
def list_addresses(db: Db, current: Current) -> list[AddressOut]:
    return service.list_addresses(db, current.user_id)


@router.post("/users/me/addresses", status_code=HTTPStatus.CREATED, tags=["addresses"])
def add_address(body: AddressIn, db: Db, current: Current) -> None:
    service.add_address(db, current.user_id, body)


@router.delete(
    "/users/me/addresses/{address_id}", status_code=HTTPStatus.NO_CONTENT, tags=["addresses"]
)
def remove_address(address_id: UUID, db: Db, current: Current) -> None:
    service.remove_address(db, current.user_id, address_id)
