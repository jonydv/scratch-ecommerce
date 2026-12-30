"""Customer profile. Personal data lives here, away from sales records."""

from http import HTTPStatus
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.customers.constants import (
    MAX_ADDRESSES,
    WAITING_LIST_CONSENT,
    WAITING_LIST_PAGE_SIZE,
)
from app.modules.customers.enums import CustomerAction
from app.modules.customers.models import Address, Customer, WaitingListEntry
from app.modules.customers.schemas import AddressIn, AddressOut
from app.modules.shipping import service as shipping


def _find(db: Session, user_id: UUID) -> Customer | None:
    return db.scalar(select(Customer).where(Customer.user_id == user_id))


def save_profile(db: Session, user_id: UUID, full_name: str) -> None:
    customer = _find(db, user_id)
    if customer:
        customer.full_name = full_name
    else:
        db.add(Customer(user_id=user_id, full_name=full_name))


def get_full_name(db: Session, user_id: UUID) -> str:
    customer = _find(db, user_id)
    return customer.full_name if customer else ""


def get_full_names(db: Session, user_ids: list[UUID]) -> dict[UUID, str]:
    query = select(Customer).where(Customer.user_id.in_(user_ids))
    return {customer.user_id: customer.full_name for customer in db.scalars(query)}


def delete_profile(db: Session, user_id: UUID) -> None:
    db.execute(delete(Address).where(Address.user_id == user_id))
    db.execute(delete(Customer).where(Customer.user_id == user_id))


def join_waiting_list(db: Session, email: str) -> None:
    """Joining twice is not an error, so the answer does not reveal who is on the list."""
    entry = insert(WaitingListEntry).values(
        email=email.strip().lower(), consent_version=WAITING_LIST_CONSENT
    )
    db.execute(entry.on_conflict_do_nothing(index_elements=["email"]))
    db.commit()


def list_waiting(
    db: Session, actor: Actor, *, before: UUID | None
) -> tuple[list[WaitingListEntry], int, bool]:
    """Newest first, with the total. The flag says whether there are older ones."""
    require(actor, Permission.MANAGE_WAITING_LIST)
    query = select(WaitingListEntry).order_by(WaitingListEntry.id.desc())
    if before:
        query = query.where(WaitingListEntry.id < before)
    entries = list(db.scalars(query.limit(WAITING_LIST_PAGE_SIZE + 1)))
    total = db.scalar(select(func.count()).select_from(WaitingListEntry)) or 0
    return entries[:WAITING_LIST_PAGE_SIZE], total, len(entries) > WAITING_LIST_PAGE_SIZE


def remove_from_waiting_list(db: Session, actor: Actor, entry_id: UUID) -> None:
    """For whoever asks to have their address deleted (Ley 25.326)."""
    require(actor, Permission.MANAGE_WAITING_LIST)
    entry = db.get(WaitingListEntry, entry_id)
    if entry is None:
        return
    db.delete(entry)
    # The address stays out of the record, which cannot be erased.
    audit.record(
        db,
        action=CustomerAction.WAITING_LIST_REMOVED,
        entity_type="waiting_list_entry",
        entity_id=entry_id,
        actor_id=actor.user_id,
    )
    db.commit()


def list_addresses(db: Session, user_id: UUID) -> list[AddressOut]:
    names = shipping.locality_names(db)
    query = select(Address).where(Address.user_id == user_id).order_by(Address.id)
    return [
        AddressOut(
            id=address.id,
            locality_id=address.locality_id,
            locality_name=names.get(address.locality_id, ""),
            street=address.street,
            number=address.number,
            reference=address.reference,
            phone=address.phone,
            latitude=address.latitude,
            longitude=address.longitude,
        )
        for address in db.scalars(query)
    ]


def _audit_address(db: Session, action: CustomerAction, address_id: UUID, user_id: UUID) -> None:
    # What the address says stays out of the record, which cannot be erased.
    audit.record(db, action=action, entity_type="address", entity_id=address_id, actor_id=user_id)


def _count_addresses(db: Session, user_id: UUID) -> int:
    count = select(func.count()).select_from(Address).where(Address.user_id == user_id)
    return db.scalar(count) or 0


def _insert_address(db: Session, user_id: UUID, data: AddressIn) -> None:
    # A subclass may carry more than the address.
    address = Address(user_id=user_id, **data.model_dump(include=set(AddressIn.model_fields)))
    db.add(address)
    db.flush()
    _audit_address(db, CustomerAction.ADDRESS_ADDED, address.id, user_id)


def remember_address(db: Session, user_id: UUID, data: AddressIn) -> None:
    """
    Keeps the address an order goes to, within the caller's transaction. It never gets in
    the way of the order: a repeated one, or one too many, is left out.
    """
    same = select(Address).where(
        Address.user_id == user_id,
        Address.locality_id == data.locality_id,
        Address.street == data.street,
        Address.number == data.number,
        Address.reference == data.reference,
    )
    if saved := db.scalar(same.limit(1)):
        if data.latitude is not None:
            saved.latitude, saved.longitude = data.latitude, data.longitude
    elif _count_addresses(db, user_id) < MAX_ADDRESSES:
        _insert_address(db, user_id, data)


def add_address(db: Session, user_id: UUID, data: AddressIn) -> None:
    if data.locality_id not in shipping.locality_names(db):
        raise AppError(ErrorCode.NOT_FOUND, "Locality not found", HTTPStatus.NOT_FOUND)
    if _count_addresses(db, user_id) >= MAX_ADDRESSES:
        raise AppError(ErrorCode.TOO_MANY_ADDRESSES, "Too many addresses", HTTPStatus.CONFLICT)
    _insert_address(db, user_id, data)
    db.commit()


def remove_address(db: Session, user_id: UUID, address_id: UUID) -> None:
    """Someone else's address answers the same as one that does not exist."""
    address = db.get(Address, address_id)
    if address is None or address.user_id != user_id:
        return
    db.delete(address)
    _audit_address(db, CustomerAction.ADDRESS_REMOVED, address_id, user_id)
    db.commit()
