from enum import StrEnum


class PaymentStatus(StrEnum):
    """docs/plan/03-domain-model-and-states.md."""

    CREATED = "created"
    PENDING = "pending"
    APPROVED = "approved"
    EXPIRED = "expired"
    REFUND_PENDING = "refund_pending"
    REFUND_FAILED = "refund_failed"
    REFUNDED = "refunded"


class PaymentProvider(StrEnum):
    TALO = "talo"


class PaymentAction(StrEnum):
    APPROVED = "payment.approved"
    REFUNDED = "payment.refunded"
    REFUND_SENT = "payment.refund_sent"
    REFUND_FAILED = "payment.refund_failed"
