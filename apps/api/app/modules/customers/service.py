"""Customer profile. Personal data lives here, away from sales records."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.customers.models import Customer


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
