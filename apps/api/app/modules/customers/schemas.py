from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modules.customers.constants import PHONE_PATTERN


class WaitingListIn(BaseModel):
    email: EmailStr
    # Nothing is stored without it.
    consent: Literal[True]


class WaitingListEntryOut(BaseModel):
    id: UUID
    email: str
    created_at: datetime


class WaitingListPageOut(BaseModel):
    items: list[WaitingListEntryOut]
    total: int
    next_cursor: UUID | None


class AddressIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    locality_id: UUID
    street: str = Field(min_length=1, max_length=120)
    number: str = Field("", max_length=20)
    reference: str = Field(min_length=1, max_length=300)
    phone: str = Field(pattern=PHONE_PATTERN)


class AddressOut(AddressIn):
    id: UUID
    # Empty if the store stopped delivering there.
    locality_name: str
