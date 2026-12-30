from enum import StrEnum


class EmailStatus(StrEnum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    BOUNCED = "bounced"
    FAILED = "failed"


class EmailTemplate(StrEnum):
    ORDER_PAYMENT = "order_payment"
    ORDER_PAID = "order_paid"
    ORDER_DISPATCHED = "order_dispatched"
    ORDER_DELIVERED = "order_delivered"
    ORDER_DELIVERY_FAILED = "order_delivery_failed"
    EMAIL_CHANGE_REQUESTED = "email_change_requested"
    CONFIRM_NEW_EMAIL = "confirm_new_email"
    EMAIL_CHANGED = "email_changed"
    STAFF_CODE = "staff_code"
    VERIFY_EMAIL = "verify_email"
    WELCOME = "welcome"
    ALREADY_REGISTERED = "already_registered"
    RESET_PASSWORD = "reset_password"  # noqa: S105  (a template name)
    PASSWORD_CHANGED = "password_changed"  # noqa: S105
