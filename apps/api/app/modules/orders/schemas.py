from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.modules.customers.schemas import AddressIn
from app.modules.orders.enums import OrderStatus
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


class StaffOrderSummaryOut(OrderSummaryOut):
    full_name: str
    locality_name: str
    delivery_date: date
    # Money arrived that did not confirm the order: a person has to look.
    needs_review: bool


class OrderHistoryOut(BaseModel):
    created_at: datetime
    status: OrderStatus
    by_staff: bool
    reason: str


class StaffOrderOut(OrderOut):
    full_name: str
    email: str
    phone: str
    street: str
    street_number: str
    reference: str
    available_until: date | None
    needs_review: bool
    history: list[OrderHistoryOut]
    attempts: list[AttemptOut]


class StaffOrderPageOut(BaseModel):
    items: list[StaffOrderSummaryOut]
    next_cursor: UUID | None


class ConfirmOrderIn(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class FulfilmentItemOut(BaseModel):
    product_name: str
    option_values: dict[str, str]
    quantity: int


class FulfilmentOrderOut(BaseModel):
    """What it takes to pack and deliver, without what was charged."""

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
    available_until: date | None
    items: list[FulfilmentItemOut]
    # False once the only retry was used.
    can_retry: bool


class DeliveredIn(BaseModel):
    receiver_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
    ]
    receiver_document: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=6, max_length=20)
    ]


class ReasonIn(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
