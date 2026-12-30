"""Charging an order. It does not know what an order is: it gets an id and an amount."""

import logging
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.settings import get_settings
from app.integrations.talo import TaloClient, TaloError, TaloPayment, TaloStatus, get_talo_client
from app.modules.audit import service as audit
from app.modules.audit.enums import ActorType
from app.modules.payments.constants import MOTIVE, WEBHOOK_PATH
from app.modules.payments.enums import PaymentAction, PaymentProvider, PaymentStatus
from app.modules.payments.models import Payment
from app.modules.payments.schemas import PaymentOut

CURRENCY = "ARS"

logger = logging.getLogger(__name__)


def is_available() -> bool:
    return get_talo_client() is not None


def create(db: Session, order_id: UUID, amount_cents: int, expires_at: datetime) -> None:
    """Saved with the order. The provider is asked afterwards, once both exist."""
    db.add(
        Payment(
            order_id=order_id,
            provider=PaymentProvider.TALO,
            status=PaymentStatus.CREATED,
            amount_cents=amount_cents,
            currency=CURRENCY,
            expires_at=expires_at,
        )
    )


def _find(db: Session, order_id: UUID) -> Payment | None:
    return db.scalar(select(Payment).where(Payment.order_id == order_id).with_for_update())


def get(db: Session, order_id: UUID) -> PaymentOut | None:
    payment = db.scalar(select(Payment).where(Payment.order_id == order_id))
    return PaymentOut.model_validate(payment) if payment else None


def order_of(db: Session, provider_payment_id: str) -> UUID | None:
    query = select(Payment.order_id).where(Payment.provider_payment_id == provider_payment_id)
    return db.scalar(query)


def with_unsettled_money(db: Session) -> list[UUID]:
    """Orders that received money that did not confirm them."""
    query = select(Payment.order_id).where(
        Payment.received_cents > 0, Payment.status != PaymentStatus.APPROVED
    )
    return list(db.scalars(query))


def _matches(payment: Payment, remote: TaloPayment) -> bool:
    """The answer has to be about this payment and for its amount."""
    return (
        remote.external_id == payment.id.hex
        and remote.price_cents == payment.amount_cents
        and remote.currency == payment.currency
    )


def _ask_for_it(client: TaloClient, payment: Payment, number: str) -> TaloPayment:
    base = get_settings().api_public_url.rstrip("/")
    remote = client.create_payment(
        external_id=payment.id.hex,
        amount_cents=payment.amount_cents,
        motive=MOTIVE.format(number=number),
        webhook_url=f"{base}{WEBHOOK_PATH}" if base else "",
    )
    if payment.expires_at > utc_now():
        client.set_expiration(remote.id, payment.expires_at)
    return remote


def refresh(
    db: Session, order_id: UUID, number: str, *, min_age: timedelta
) -> PaymentStatus | None:
    """
    Brings the payment up to date with Talo, asking for it first when it was never
    created. Does not commit. A provider that fails leaves everything as it was.
    """
    payment = _find(db, order_id)
    client = get_talo_client()
    if payment is None:
        return None
    status = PaymentStatus(payment.status)
    now = utc_now()
    recent = payment.checked_at is not None and now - payment.checked_at < min_age
    if client is None or status == PaymentStatus.APPROVED or recent:
        return status
    try:
        if payment.provider_payment_id is None:
            remote = _ask_for_it(client, payment, number)
        else:
            remote = client.get_payment(payment.provider_payment_id)
    except TaloError as error:
        logger.warning("Talo failed for payment_id=%s: %s", payment.id, error)
        return status
    if not _matches(payment, remote):
        logger.error("Talo answered about something else, payment_id=%s", payment.id)
        return status
    payment.provider_payment_id = remote.id
    payment.cvu, payment.alias = remote.cvu, remote.alias
    payment.received_cents = remote.received_cents
    payment.checked_at = now
    if remote.status == TaloStatus.SUCCESS:
        approve(db, order_id)
    elif remote.status == TaloStatus.EXPIRED:
        payment.status = PaymentStatus.EXPIRED
    else:
        # Less or more than asked stays pending, for a person to decide.
        payment.status = PaymentStatus.PENDING
    return PaymentStatus(payment.status)


def approve(db: Session, order_id: UUID, actor_id: UUID | None = None) -> None:
    """Only after asking Talo: by `refresh`, or by a person who accepts another amount."""
    payment = _find(db, order_id)
    if payment is None or payment.status == PaymentStatus.APPROVED:
        return
    payment.status = PaymentStatus.APPROVED
    audit.record(
        db,
        action=PaymentAction.APPROVED,
        entity_type="payment",
        entity_id=payment.id,
        actor_id=actor_id,
        actor_type=ActorType.PERSON if actor_id else ActorType.SYSTEM,
        after={"received_cents": payment.received_cents, "amount_cents": payment.amount_cents},
    )
