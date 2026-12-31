"""Charging an order. It does not know what an order is: it gets an id and an amount."""

import logging
from datetime import datetime, timedelta
from http import HTTPStatus
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.settings import get_settings
from app.integrations.talo import (
    TaloClient,
    TaloError,
    TaloPayment,
    TaloRefundStatus,
    TaloStatus,
    get_talo_client,
)
from app.modules.audit import service as audit
from app.modules.audit.enums import ActorType
from app.modules.payments.constants import MOTIVE, WEBHOOK_PATH
from app.modules.payments.enums import PaymentAction, PaymentProvider, PaymentStatus
from app.modules.payments.models import Payment
from app.modules.payments.schemas import PaymentOut, RefundOut

CURRENCY = "ARS"
# Nothing about these is asked while looking for money that came in.
SETTLED = (
    PaymentStatus.APPROVED,
    PaymentStatus.REFUND_PENDING,
    PaymentStatus.REFUND_FAILED,
    PaymentStatus.REFUNDED,
)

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


def with_unsettled_money(db: Session, *, cancelled: list[UUID]) -> list[UUID]:
    """
    Orders that received money that did not confirm them, and those of `cancelled`
    whose money was not returned yet.
    """
    query = select(Payment.order_id).where(
        Payment.received_cents > 0,
        Payment.status != PaymentStatus.REFUNDED,
        or_(Payment.status != PaymentStatus.APPROVED, Payment.order_id.in_(cancelled)),
    )
    return list(db.scalars(query))


def record_refund(db: Session, order_id: UUID, actor_id: UUID) -> int:
    """
    Writes down that a person sent back what was received. Returns that amount, and zero
    when there is nothing to return or it was already written down.
    """
    payment = _find(db, order_id)
    if payment is None or payment.status == PaymentStatus.REFUNDED or not payment.received_cents:
        return 0
    payment.status = PaymentStatus.REFUNDED
    audit.record(
        db,
        action=PaymentAction.REFUNDED,
        entity_type="payment",
        entity_id=payment.id,
        actor_id=actor_id,
        after={"refunded_cents": payment.received_cents},
    )
    return payment.received_cents


def _unavailable() -> AppError:
    return AppError(ErrorCode.REFUND_UNAVAILABLE, "Talo could not refund it", HTTPStatus.CONFLICT)


def _refund_of(remote: TaloPayment) -> RefundOut | None:
    """What Talo is sending back or already sent. None when nothing is on its way."""
    live = [refund for refund in remote.refunds if refund.status != TaloRefundStatus.FAILED]
    if not live:
        return None
    pending = any(refund.status == TaloRefundStatus.PENDING for refund in live)
    return RefundOut(
        status=PaymentStatus.REFUND_PENDING if pending else PaymentStatus.REFUNDED,
        amount_cents=sum(refund.amount_cents for refund in live),
        reference=live[-1].id,
    )


def _ask_about(client: TaloClient, payment: Payment) -> TaloPayment | None:
    if payment.provider_payment_id is None:
        return None
    try:
        remote = client.get_payment(payment.provider_payment_id)
    except TaloError as error:
        logger.warning("Talo failed for payment_id=%s: %s", payment.id, error)
        return None
    return remote if _matches(payment, remote) else None


def _audit_refund(
    db: Session, payment: Payment, action: PaymentAction, actor_id: UUID | None, cents: int
) -> None:
    audit.record(
        db,
        action=action,
        entity_type="payment",
        entity_id=payment.id,
        actor_id=actor_id,
        actor_type=ActorType.PERSON if actor_id else ActorType.SYSTEM,
        after={"refunded_cents": cents},
    )


def send_refund(db: Session, order_id: UUID, actor_id: UUID) -> RefundOut:
    """
    Asks Talo to send back everything received. It looks first, so that a refund whose
    answer was lost is taken up instead of sent again. Does not commit.
    """
    payment = _find(db, order_id)
    client = get_talo_client()
    if payment is None or client is None or payment.status == PaymentStatus.REFUNDED:
        raise _unavailable()
    remote = _ask_about(client, payment)
    if remote is None or not remote.received_cents:
        raise _unavailable()
    refund = _refund_of(remote)
    if refund is None:
        try:
            client.refund(remote.id)
        except TaloError as error:
            logger.warning("Talo refused a refund, payment_id=%s: %s", payment.id, error)
        # Whatever the answer, what Talo has now is what counts.
        after = _ask_about(client, payment)
        refund = _refund_of(after) if after else None
    if refund is None:
        raise _unavailable()
    if refund.amount_cents < remote.received_cents:
        raise AppError(
            ErrorCode.REFUNDED_IN_PART,
            "Part of it was refunded outside the store",
            HTTPStatus.CONFLICT,
        )
    payment.status = refund.status
    payment.received_cents = remote.received_cents
    _audit_refund(db, payment, PaymentAction.REFUND_SENT, actor_id, refund.amount_cents)
    return refund


def check_refund(db: Session, order_id: UUID) -> RefundOut | None:
    """Asks how a pending refund ended. None while there is nothing new. Does not commit."""
    payment = _find(db, order_id)
    client = get_talo_client()
    if payment is None or client is None or payment.status != PaymentStatus.REFUND_PENDING:
        return None
    remote = _ask_about(client, payment)
    if remote is None or not remote.refunds:
        return None
    refund = _refund_of(remote)
    if refund is None:
        payment.status = PaymentStatus.REFUND_FAILED
        _audit_refund(db, payment, PaymentAction.REFUND_FAILED, None, 0)
        return RefundOut(status=PaymentStatus.REFUND_FAILED, amount_cents=0, reference="")
    if refund.status == PaymentStatus.REFUND_PENDING:
        return None
    payment.status = PaymentStatus.REFUNDED
    _audit_refund(db, payment, PaymentAction.REFUNDED, None, refund.amount_cents)
    return refund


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
    settled = status in SETTLED
    if client is None or settled or recent:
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
