from enum import StrEnum


class EmailStatus(StrEnum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    BOUNCED = "bounced"
    FAILED = "failed"


class EmailTemplate(StrEnum):
    STAFF_CODE = "staff_code"
    VERIFY_EMAIL = "verify_email"
    WELCOME = "welcome"
    ALREADY_REGISTERED = "already_registered"
    RESET_PASSWORD = "reset_password"  # noqa: S105  (a template name)
    PASSWORD_CHANGED = "password_changed"  # noqa: S105
