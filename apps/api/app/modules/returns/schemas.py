from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.modules.catalog.schemas import VariantChoice
from app.modules.orders.enums import OrderStatus
from app.modules.returns.enums import ExchangeStatus, ReturnStatus, ReturnStep

Note = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]


class ReturnFromLinkIn(BaseModel):
    reason: Reason = ""


class ReturnIn(ReturnFromLinkIn):
    order_number: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)
    ]
    email: EmailStr


class ReturnOut(BaseModel):
    """What the customer sees."""

    number: str
    order_number: str
    status: ReturnStatus
    created_at: datetime
    pickup_date: date | None
    refunded_cents: int | None


class ExchangeOut(BaseModel):
    """What the customer sees."""

    status: ExchangeStatus
    product_name: str
    old_option_values: dict[str, str]
    new_option_values: dict[str, str]
    quantity: int
    visit_date: date | None


class OrderReturnOut(BaseModel):
    request: ReturnOut | None
    can_request: bool
    exchange: ExchangeOut | None


class StaffReturnOut(BaseModel):
    id: UUID
    number: str
    status: ReturnStatus
    step: ReturnStep
    created_at: datetime
    order_id: UUID
    order_number: str
    order_status: OrderStatus
    full_name: str
    phone: str
    locality_name: str
    street: str
    street_number: str
    reference: str
    latitude: float | None
    longitude: float | None
    reason: str
    pickup_date: date | None
    damaged: bool | None
    inspection_note: str
    closing_note: str
    refund_note: str
    can_close: bool
    # Talo tried to send the money back and could not.
    refund_failed: bool
    # Empty for whoever cannot see what was charged.
    received_cents: int | None
    refunded_cents: int | None


class InspectionIn(BaseModel):
    damaged: bool
    note: Reason = ""


class NoteIn(BaseModel):
    note: Note


class StaffExchangeOut(ExchangeOut):
    id: UUID
    created_at: datetime
    order_id: UUID
    order_number: str
    full_name: str
    phone: str
    locality_name: str
    street: str
    street_number: str
    reference: str
    latitude: float | None
    longitude: float | None
    damaged: bool | None
    inspection_note: str
    closing_note: str


class ExchangeLineOut(BaseModel):
    item_id: UUID
    product_name: str
    option_values: dict[str, str]
    quantity: int
    choices: list[VariantChoice]


class OrderExchangeOut(BaseModel):
    exchange: StaffExchangeOut | None
    # Empty when no exchange can start, or the person may not start one.
    lines: list[ExchangeLineOut]


class ExchangeIn(BaseModel):
    item_id: UUID
    variant_id: UUID
    quantity: Annotated[int, Field(gt=0)] = 1
