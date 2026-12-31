from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.modules.customers.schemas import AddressIn
from app.modules.orders.enums import OrderStatus, OrderView
from app.modules.payments.schemas import PaymentOut
from app.modules.shipping.enums import RunZone
from app.modules.shipping.schemas import AttemptOut

Text = Annotated[str, StringConstraints(strip_whitespace=True)]


class CheckoutIn(AddressIn):
    idempotency_key: UUID
    email: EmailStr
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]
    available_until: date | None = None
    # Only for whoever is signed in.
    save_address: bool = False
    # The total the customer saw. Another one means something changed meanwhile.
    expected_total_cents: int = Field(ge=0)


class CheckoutOut(BaseModel):
    order_id: UUID
    access_token: str


class OrderItemOut(BaseModel):
    product_name: str
    option_values: dict[str, str]
    unit_price_cents: int
    quantity: int
    total_cents: int


class OrderSummaryOut(BaseModel):
    id: UUID
    number: str
    created_at: datetime
    status: OrderStatus
    total_cents: int


class OrderOut(OrderSummaryOut):
    items: list[OrderItemOut]
    subtotal_cents: int
    shipping_cents: int
    delivery_date: date
    locality_name: str
    payment: PaymentOut | None


class OwnOrderOut(OrderSummaryOut):
    access_token: str


class OrderHistoryOut(BaseModel):
    created_at: datetime
    status: OrderStatus
    by_staff: bool
    reason: str


class StaffOrderSummaryOut(BaseModel):
    id: UUID
    number: str
    created_at: datetime
    status: OrderStatus
    full_name: str
    locality_name: str
    delivery_date: date
    # Empty for whoever cannot see what was charged.
    total_cents: int | None
    # Money arrived that did not confirm the order: a person has to look.
    needs_review: bool
    # The customer took the purchase back.
    withdrawn: bool


class StaffOrderItemOut(BaseModel):
    product_name: str
    option_values: dict[str, str]
    quantity: int
    total_cents: int | None


class StaffOrderOut(StaffOrderSummaryOut):
    items: list[StaffOrderItemOut]
    subtotal_cents: int | None
    shipping_cents: int | None
    payment: PaymentOut | None
    email: str
    phone: str
    street: str
    street_number: str
    reference: str
    latitude: float | None
    longitude: float | None
    available_until: date | None
    history: list[OrderHistoryOut]
    attempts: list[AttemptOut]
    # False once the only retry was used.
    can_retry: bool


class StaffOrderPageOut(BaseModel):
    items: list[StaffOrderSummaryOut]
    next_cursor: UUID | None
    counts: dict[OrderView, int]


class ConfirmOrderIn(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class RouteItemOut(BaseModel):
    product_name: str
    option_values: dict[str, str]
    quantity: int


class RouteOrderOut(BaseModel):
    """What it takes to deliver, without what was charged."""

    id: UUID
    number: str
    status: OrderStatus
    delivery_date: date
    zone: RunZone
    locality_name: str
    full_name: str
    phone: str
    street: str
    street_number: str
    reference: str
    latitude: float | None
    longitude: float | None
    available_until: date | None
    items: list[RouteItemOut]
    can_retry: bool
    # Do not hand it over: bring it back.
    withdrawn: bool


class OrderLine(BaseModel):
    """A line of an order, for who changes what the customer has."""

    id: UUID
    variant_id: UUID
    product_name: str
    option_values: dict[str, str]
    quantity: int


class OrderFacts(BaseModel):
    """What other modules need to know about an order."""

    number: str
    status: OrderStatus
    user_id: UUID | None
    email: str
    full_name: str
    phone: str
    locality_id: UUID
    locality_name: str
    street: str
    street_number: str
    reference: str
    latitude: float | None
    longitude: float | None


class SuspensionIn(BaseModel):
    """A day whose run does not go out."""

    day: date
    # Where to move its orders. Without it, each goes to its locality's next run.
    new_day: date | None = None
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class DepartureIn(BaseModel):
    order_ids: Annotated[list[UUID], Field(min_length=1, max_length=200)]


class DeliveredIn(BaseModel):
    receiver_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
    ]
    receiver_document: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=6, max_length=20)
    ]


class ReasonIn(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
