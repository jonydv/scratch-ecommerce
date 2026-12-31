from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, StringConstraints

from app.modules.orders.enums import OrderStatus
from app.modules.returns.enums import ReturnStatus, ReturnStep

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


class OrderReturnOut(BaseModel):
    request: ReturnOut | None
    can_request: bool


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
