"""Email delivery: Resend where there is a key, the local mailbox otherwise."""

import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from functools import lru_cache
from typing import Protocol

import httpx2

from app.core.settings import get_settings

TIMEOUT_SECONDS = 10
RESEND_URL = "https://api.resend.com/emails"


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    text: str
    html: str
    # The same key for every retry of one email, so the provider sends it once.
    idempotency_key: str = ""


class EmailSender(Protocol):
    def send(self, email: Email) -> None:
        """Raises if the email was not accepted."""
        ...


class SmtpEmailSender:
    """Plain SMTP, without credentials: only for the mailbox that runs next to the API."""

    def send(self, email: Email) -> None:
        settings = get_settings()
        message = EmailMessage()
        message["From"] = settings.email_from
        message["To"] = email.to
        message["Subject"] = email.subject
        message.set_content(email.text)
        message.add_alternative(email.html, subtype="html")
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=TIMEOUT_SECONDS) as smtp:
            smtp.send_message(message)


class ResendEmailSender:
    """https://resend.com/docs/api-reference/emails/send-email"""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def send(self, email: Email) -> None:
        headers = {"Authorization": f"Bearer {self._api_key}"}
        if email.idempotency_key:
            headers["Idempotency-Key"] = email.idempotency_key
        response = httpx2.post(
            RESEND_URL,
            headers=headers,
            json={
                "from": get_settings().email_from,
                "to": [email.to],
                "subject": email.subject,
                "text": email.text,
                "html": email.html,
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()


@lru_cache
def get_email_sender() -> EmailSender:
    api_key = get_settings().resend_api_key.get_secret_value()
    return ResendEmailSender(api_key) if api_key else SmtpEmailSender()
