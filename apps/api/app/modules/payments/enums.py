from enum import StrEnum


class PaymentStatus(StrEnum):
    """docs/plan/03-domain-model-and-states.md."""

    CREATED = "created"
    PENDING = "pending"
    APPROVED = "approved"
    EXPIRED = "expired"
    REFUNDED = "refunded"


class PaymentProvider(StrEnum):
    TALO = "talo"


class PaymentAction(StrEnum):
    APPROVED = "payment.approved"
    REFUNDED = "payment.refunded"
