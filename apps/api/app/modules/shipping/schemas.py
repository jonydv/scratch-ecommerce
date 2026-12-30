from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.modules.shipping.constants import DAYS_IN_WEEK, MAX_FEE_CENTS
from app.modules.shipping.enums import RunZone

Weekday = Annotated[int, Field(ge=0, lt=DAYS_IN_WEEK)]


class LocalityIn(BaseModel):
    weekdays: list[Weekday]
    fee_cents: Annotated[int, Field(ge=0, le=MAX_FEE_CENTS)] | None = None
    free_from_cents: Annotated[int, Field(gt=0, le=MAX_FEE_CENTS)] | None = None
    is_active: bool = True

    @field_validator("weekdays")
    @classmethod
    def in_order(cls, days: list[int]) -> list[int]:
        return sorted(set(days))


class LocalityOut(BaseModel):
    id: UUID
    name: str
    zone: RunZone
    weekdays: list[int]
    fee_cents: int | None
    free_from_cents: int | None
    is_active: bool


class DeliveryOptionOut(BaseModel):
    id: UUID
    name: str
    # 0 is Monday.
    weekdays: list[int]
    fee_cents: int | None
    free_from_cents: int | None
    next_date: date | None


class ClosureIn(BaseModel):
    day: date
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class ClosureOut(ClosureIn):
    id: UUID


class AttemptOut(BaseModel):
    created_at: datetime
    delivered: bool
    receiver_name: str
    receiver_document: str
