from enum import StrEnum


class OrderStatus(StrEnum):
    """Those reachable today. The rest arrive with preparation and delivery."""

    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    EXPIRED = "expired"


class OrderEvent(StrEnum):
    """Published for other modules."""

    PAYMENT_READY = "order.payment_ready"
    PAID = "order.paid"
    PAYMENT_NOTIFIED = "order.payment_notified"
