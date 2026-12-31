from datetime import timedelta

from app.modules.orders.enums import OrderStatus

# docs/plan/02-architecture.md, initial values.
TRANSFER_PAYMENT_EXPIRATION_HOURS = 24
# Holding stock costs nothing, so one address cannot hold it without limit.
MAX_OPEN_ORDERS_PER_EMAIL = 3
# How often someone looking at an order makes the provider be asked again.
PAYMENT_CHECK_INTERVAL = timedelta(seconds=10)
EXPIRATIONS_PER_SWEEP = 20
PAGE_SIZE = 30
ORDER_PATH = "/pedido"
WEBHOOK_PATH = "/webhooks/talo"

# The only changes of state allowed.
TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.PENDING_PAYMENT: frozenset(
        {OrderStatus.PAID, OrderStatus.EXPIRED, OrderStatus.CANCELLED}
    ),
    OrderStatus.EXPIRED: frozenset({OrderStatus.PAID, OrderStatus.CANCELLED}),
    OrderStatus.PAID: frozenset({OrderStatus.PREPARING, OrderStatus.CANCELLED}),
    OrderStatus.PREPARING: frozenset({OrderStatus.IN_TRANSIT, OrderStatus.CANCELLED}),
    OrderStatus.IN_TRANSIT: frozenset({OrderStatus.DELIVERED, OrderStatus.DELIVERY_FAILED}),
    OrderStatus.DELIVERY_FAILED: frozenset({OrderStatus.IN_TRANSIT, OrderStatus.RETURNED}),
    OrderStatus.DELIVERED: frozenset({OrderStatus.RETURNED}),
    OrderStatus.RETURNED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}
# Only these still wait for money.
AWAITING_PAYMENT = frozenset({OrderStatus.PENDING_PAYMENT, OrderStatus.EXPIRED})
# What is on the delivery route: ready to leave, out, or to be tried again.
ON_ROUTE = (OrderStatus.PREPARING, OrderStatus.IN_TRANSIT, OrderStatus.DELIVERY_FAILED)
MAX_DELIVERY_ATTEMPTS = 2
ROUTE_LIMIT = 200
