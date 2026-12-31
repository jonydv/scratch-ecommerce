from enum import StrEnum


class OrderStatus(StrEnum):
    """docs/plan/03-domain-model-and-states.md."""

    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    EXPIRED = "expired"
    PREPARING = "preparing"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    DELIVERY_FAILED = "delivery_failed"
    RETURNED = "returned"
    CANCELLED = "cancelled"


class OrderView(StrEnum):
    """The quick filters of the orders table."""

    TO_PREPARE = "to_prepare"
    READY = "ready"
    IN_TRANSIT = "in_transit"
    PROBLEM = "problem"
    ALL = "all"


class OrderEvent(StrEnum):
    """Published for other modules."""

    PAYMENT_READY = "order.payment_ready"
    PAID = "order.paid"
    PAYMENT_NOTIFIED = "order.payment_notified"
    DISPATCHED = "order.dispatched"
    DELIVERED = "order.delivered"
    DELIVERY_FAILED = "order.delivery_failed"
    EXPIRED = "order.expired"
    RESCHEDULED = "order.rescheduled"
    MONEY_AFTER_CANCELLING = "order.money_after_cancelling"
