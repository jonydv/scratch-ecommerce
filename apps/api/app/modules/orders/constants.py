from datetime import timedelta

from app.modules.orders.enums import OrderStatus

# docs/plan/02-architecture.md, initial values.
TRANSFER_PAYMENT_EXPIRATION_HOURS = 24
# Holding stock costs nothing, so one address cannot hold it without limit.
MAX_OPEN_ORDERS_PER_EMAIL = 3
# Short, and without letters that look alike. Random, so it does not tell how many sales.
NUMBER_ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
NUMBER_LENGTH = 8
# How often someone looking at an order makes the provider be asked again.
PAYMENT_CHECK_INTERVAL = timedelta(seconds=10)
EXPIRATIONS_PER_SWEEP = 20
PAGE_SIZE = 30
ORDER_PATH = "/pedido"
WEBHOOK_PATH = "/webhooks/talo"

# The only changes of state allowed.
TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.PENDING_PAYMENT: frozenset({OrderStatus.PAID, OrderStatus.EXPIRED}),
    OrderStatus.EXPIRED: frozenset({OrderStatus.PAID}),
    OrderStatus.PAID: frozenset(),
}
