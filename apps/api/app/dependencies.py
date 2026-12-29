"""What routes share: the database session and who is calling."""

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth import service as auth
from app.modules.auth import staff

SESSION_HEADER = "x-session-token"

Db = Annotated[Session, Depends(get_db)]
SessionToken = Annotated[str, Header(alias=SESSION_HEADER)]


def current_session(db: Db, token: SessionToken = "") -> auth.CurrentSession:
    return auth.authenticate(db, token)


def current_staff(db: Db, token: SessionToken = "") -> staff.StaffSession:
    return staff.authenticate(db, token)


Current = Annotated[auth.CurrentSession, Depends(current_session)]
CurrentStaff = Annotated[staff.StaffSession, Depends(current_staff)]
