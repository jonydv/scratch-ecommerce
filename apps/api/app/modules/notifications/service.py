"""Turns events of other modules into emails."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.settings import get_settings
from app.integrations.email import get_email_sender
from app.modules.audit import service as audit
from app.modules.auth import service as auth
from app.modules.auth.enums import AuthEvent, TokenPurpose
from app.modules.customers import service as customers
from app.modules.notifications.enums import EmailStatus, EmailTemplate
from app.modules.notifications.models import EmailMessage
from app.modules.notifications.templates import render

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


def register_handlers() -> None:
    for event_type in EMAILS:
        audit.subscribe(event_type, send_for_event)
