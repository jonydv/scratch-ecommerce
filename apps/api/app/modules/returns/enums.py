from enum import StrEnum


class ReturnStatus(StrEnum):
    """docs/adr/0019. The plan's `requested` is passed at once: it cannot be refused."""

    APPROVED = "approved"
    COLLECTED = "collected"
    INSPECTED = "inspected"
    REFUNDED = "refunded"
    CLOSED = "closed"


class ReturnStep(StrEnum):
    """What the store has to do next."""

    PICKUP = "pickup"
    WAIT_FOR_COURIER = "wait_for_courier"
    INSPECT = "inspect"
    REFUND = "refund"
    WAIT_FOR_REFUND = "wait_for_refund"
    NONE = "none"


class ExchangeStatus(StrEnum):
    """docs/adr/0021."""

    SCHEDULED = "scheduled"
    # The customer has the new article; the old one is on its way to be looked at.
    HANDED_OVER = "handed_over"
    EXCHANGED = "exchanged"
    CANCELLED = "cancelled"


class ReturnEvent(StrEnum):
    """Published for other modules."""

    REQUESTED = "return.requested"
    PICKUP_SCHEDULED = "return.pickup_scheduled"
    PICKUP_FAILED = "return.pickup_failed"
    REFUNDED = "return.refunded"
    EXCHANGE_SCHEDULED = "exchange.scheduled"
    EXCHANGE_VISIT_FAILED = "exchange.visit_failed"


class ReturnAction(StrEnum):
    REQUESTED = "return.requested"
    REOPENED = "return.reopened"
    COLLECTED = "return.collected"
    PICKUP_FAILED = "return.pickup_failed"
    INSPECTED = "return.inspected"
    CLOSED = "return.closed"
    REFUND_RECORDED = "return.refund_recorded"
    REFUND_SENT = "return.refund_sent"
    REFUNDED = "return.refunded"
    EXCHANGE_SCHEDULED = "exchange.scheduled"
    EXCHANGE_HANDED_OVER = "exchange.handed_over"
    EXCHANGE_VISIT_FAILED = "exchange.visit_failed"
    EXCHANGE_INSPECTED = "exchange.inspected"
    EXCHANGE_CANCELLED = "exchange.cancelled"
