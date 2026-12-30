from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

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
    # The point marked on the map, if any.
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def point_is_complete(self) -> Self:
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("A point needs both latitude and longitude")
        return self


class AddressOut(AddressIn):
    id: UUID
    # Empty if the store stopped delivering there.
    locality_name: str
