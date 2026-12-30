from enum import StrEnum


class PaymentStatus(StrEnum):
    """docs/plan/03-domain-model-and-states.md. Refund states arrive with refunds."""

    CREATED = "created"
    PENDING = "pending"
    APPROVED = "approved"
    EXPIRED = "expired"


class PaymentProvider(StrEnum):
    TALO = "talo"


class PaymentAction(StrEnum):
    APPROVED = "payment.approved"
