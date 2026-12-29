from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr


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
