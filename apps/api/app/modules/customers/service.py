"""Customer profile. Personal data lives here, away from sales records."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.customers.constants import WAITING_LIST_CONSENT, WAITING_LIST_PAGE_SIZE
from app.modules.customers.enums import CustomerAction
from app.modules.customers.models import Customer, WaitingListEntry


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
