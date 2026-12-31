"""Turns events of other modules into emails."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import STORE_TIMEZONE, utc_now
from app.core.settings import get_settings
from app.integrations.email import get_email_sender
from app.modules.audit import service as audit
from app.modules.auth import service as auth
from app.modules.auth.enums import AuthEvent, TokenPurpose
from app.modules.customers import service as customers
from app.modules.notifications.enums import EmailStatus, EmailTemplate
from app.modules.notifications.models import EmailMessage
from app.modules.notifications.templates import render
from app.modules.orders import service as orders
from app.modules.orders.enums import OrderEvent
from app.modules.returns import service as returns
from app.modules.returns.enums import ReturnEvent

# Where the backoffice lists them.
STORE_RETURNS_PATH = "/backoffice/arrepentimientos"
STORE_ORDER_PATH = "/backoffice/pedidos"

# Event, its email, and the link it carries. Without a purpose it points to the store.
EMAILS: dict[AuthEvent, tuple[EmailTemplate, TokenPurpose | None]] = {
    AuthEvent.STAFF_CODE_REQUESTED: (EmailTemplate.STAFF_CODE, None),
    AuthEvent.EMAIL_CHANGE_REQUESTED: (EmailTemplate.EMAIL_CHANGE_REQUESTED, None),
    AuthEvent.NEW_EMAIL_TO_CONFIRM: (EmailTemplate.CONFIRM_NEW_EMAIL, TokenPurpose.CHANGE_EMAIL),
    AuthEvent.EMAIL_CHANGED: (EmailTemplate.EMAIL_CHANGED, None),
    AuthEvent.VERIFICATION_REQUESTED: (EmailTemplate.VERIFY_EMAIL, TokenPurpose.VERIFY_EMAIL),
    AuthEvent.EMAIL_VERIFIED: (EmailTemplate.WELCOME, None),
    AuthEvent.ALREADY_REGISTERED: (EmailTemplate.ALREADY_REGISTERED, None),
    AuthEvent.PASSWORD_RESET_REQUESTED: (
        EmailTemplate.RESET_PASSWORD,
        TokenPurpose.RESET_PASSWORD,
    ),
    AuthEvent.PASSWORD_CHANGED: (EmailTemplate.PASSWORD_CHANGED, None),
}


def send_for_event(db: Session, event: audit.Event) -> None:
    """Raises if the provider fails, so the queue retries. Never sends twice."""
    template, purpose = EMAILS[AuthEvent(event.type)]
    user_id = UUID(event.payload["user_id"])
    message = db.scalar(
        select(EmailMessage).where(
            EmailMessage.event_id == event.id, EmailMessage.template == template
        )
    )
    if message is None:
        message = EmailMessage(
            event_id=event.id, user_id=user_id, template=template, status=EmailStatus.QUEUED
        )
        db.add(message)
    elif message.status == EmailStatus.SENT:
        return

    # The one email that does not go to the address of the account.
    recipient = (
        auth.get_new_email(db, UUID(event.payload["token_id"]))
        if purpose == TokenPurpose.CHANGE_EMAIL
        else auth.find_email(db, user_id)
    )
    if recipient is None:  # the account was closed in the meantime
        message.status = EmailStatus.FAILED
        return

    link = str(get_settings().site_url)
    code = ""
    if purpose:
        link = auth.build_link(purpose, UUID(event.payload["token_id"]))
    elif template == EmailTemplate.STAFF_CODE:
        code = auth.staff_code(UUID(event.payload["challenge_id"]))
    get_email_sender().send(
        render(
            template,
            to=recipient,
            name=customers.get_full_name(db, user_id),
            link=link,
            code=code,
            key=f"{event.id}/{template}",
        )
    )
    message.status = EmailStatus.SENT
    message.sent_at = utc_now()


ORDER_EMAILS = {
    OrderEvent.PAYMENT_READY: EmailTemplate.ORDER_PAYMENT,
    OrderEvent.PAID: EmailTemplate.ORDER_PAID,
    OrderEvent.DISPATCHED: EmailTemplate.ORDER_DISPATCHED,
    OrderEvent.DELIVERED: EmailTemplate.ORDER_DELIVERED,
    OrderEvent.DELIVERY_FAILED: EmailTemplate.ORDER_DELIVERY_FAILED,
    OrderEvent.EXPIRED: EmailTemplate.ORDER_EXPIRED,
    OrderEvent.RESCHEDULED: EmailTemplate.ORDER_RESCHEDULED,
}
# docs/plan/08-emails-and-operations.md: the store hears about these too.
ORDER_STORE_EMAILS = {
    OrderEvent.PAID: EmailTemplate.ORDER_PAID_FOR_STORE,
    OrderEvent.DELIVERY_FAILED: EmailTemplate.DELIVERY_FAILED_FOR_STORE,
}


def _money(cents: int) -> str:
    """1234567 -> $ 12.345,67"""
    whole, rest = divmod(cents, 100)
    return f"$ {whole:,}".replace(",", ".") + f",{rest:02d}"


def _send_once(  # noqa: PLR0913
    db: Session,
    event: audit.Event,
    template: EmailTemplate,
    *,
    to: str,
    name: str,
    user_id: UUID | None,
    link: str,
    values: dict[str, str],
) -> None:
    message = db.scalar(
        select(EmailMessage).where(
            EmailMessage.event_id == event.id, EmailMessage.template == template
        )
    )
    if message is None:
        message = EmailMessage(
            event_id=event.id, user_id=user_id, template=template, status=EmailStatus.QUEUED
        )
        db.add(message)
    elif message.status == EmailStatus.SENT:
        return
    key = f"{event.id}/{template}"
    get_email_sender().send(render(template, to=to, name=name, link=link, key=key, values=values))
    message.status = EmailStatus.SENT
    message.sent_at = utc_now()


def send_for_order(db: Session, event: audit.Event) -> None:
    kind = OrderEvent(event.type)
    order_id = UUID(event.payload["order_id"])
    order, recipient, name, user_id = orders.email_facts(db, order_id)
    payment = order.payment
    values = {"number": order.number, "date": f"{order.delivery_date:%d/%m/%Y}"}
    if payment:
        limit = payment.expires_at.astimezone(STORE_TIMEZONE)
        values |= {
            "amount": _money(payment.amount_cents),
            "alias": payment.alias,
            "cvu": payment.cvu,
            "deadline": f"{limit:%d/%m/%Y a las %H:%M}",
        }
    _send_once(
        db,
        event,
        ORDER_EMAILS[kind],
        to=recipient,
        name=name,
        user_id=user_id,
        link=orders.link(order_id),
        values=values,
    )
    store = get_settings().store_notifications_email
    if kind in ORDER_STORE_EMAILS and store:
        backoffice = str(get_settings().site_url).rstrip("/") + STORE_ORDER_PATH
        _send_once(
            db,
            event,
            ORDER_STORE_EMAILS[kind],
            to=store,
            name="equipo",
            user_id=None,
            link=f"{backoffice}/{order_id}",
            values=values,
        )


RETURN_EMAILS = {
    ReturnEvent.REQUESTED: EmailTemplate.RETURN_RECEIVED,
    ReturnEvent.PICKUP_SCHEDULED: EmailTemplate.RETURN_PICKUP,
    ReturnEvent.PICKUP_FAILED: EmailTemplate.RETURN_PICKUP_FAILED,
    ReturnEvent.REFUNDED: EmailTemplate.RETURN_REFUNDED,
}


def send_for_return(db: Session, event: audit.Event) -> None:
    kind = ReturnEvent(event.type)
    request, email, name, user_id, link = returns.email_facts(db, UUID(event.payload["return_id"]))
    values = {"number": request.number, "order": request.order_number}
    if request.pickup_date:
        values["date"] = f"{request.pickup_date:%d/%m/%Y}"
    if request.refunded_cents:
        values["amount"] = _money(request.refunded_cents)
    _send_once(
        db,
        event,
        RETURN_EMAILS[kind],
        to=email,
        name=name,
        user_id=user_id,
        link=link,
        values=values,
    )
    store = get_settings().store_notifications_email
    if kind == ReturnEvent.REQUESTED and store:
        backoffice = str(get_settings().site_url).rstrip("/") + STORE_RETURNS_PATH
        _send_once(
            db,
            event,
            EmailTemplate.RETURN_FOR_STORE,
            to=store,
            name="equipo",
            user_id=None,
            link=backoffice,
            values=values,
        )


EXCHANGE_EMAILS = {
    ReturnEvent.EXCHANGE_SCHEDULED: EmailTemplate.EXCHANGE_SCHEDULED,
    ReturnEvent.EXCHANGE_VISIT_FAILED: EmailTemplate.EXCHANGE_VISIT_FAILED,
}


def send_for_exchange(db: Session, event: audit.Event) -> None:
    exchange, number, email, name, user_id, link = returns.exchange_email_facts(
        db, UUID(event.payload["exchange_id"])
    )
    day = f"{exchange.visit_date:%d/%m/%Y}" if exchange.visit_date else "a confirmar"
    values = {
        "order": number,
        "date": day,
        "product": exchange.product_name,
        "old": ", ".join(exchange.old_option_values.values()),
        "new": ", ".join(exchange.new_option_values.values()),
    }
    _send_once(
        db,
        event,
        EXCHANGE_EMAILS[ReturnEvent(event.type)],
        to=email,
        name=name,
        user_id=user_id,
        link=link,
        values=values,
    )


def register_handlers() -> None:
    for exchange_event in EXCHANGE_EMAILS:
        audit.subscribe(exchange_event, send_for_exchange)
    for return_event in RETURN_EMAILS:
        audit.subscribe(return_event, send_for_return)
    for order_event in ORDER_EMAILS:
        audit.subscribe(order_event, send_for_order)
    for account_event in EMAILS:
        audit.subscribe(account_event, send_for_event)
