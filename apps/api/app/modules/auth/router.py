"""HTTP only: reads the request, calls the service, shapes the response."""

from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth import service
from app.modules.auth.schemas import (
    CurrentUserOut,
    EmailIn,
    LoginIn,
    PasswordChangeIn,
    PasswordResetIn,
    RegistrationIn,
    SessionOut,
    TokenIn,
)
from app.modules.customers import service as customers

SESSION_HEADER = "x-session-token"

router = APIRouter(tags=["auth"])

Db = Annotated[Session, Depends(get_db)]


def current_session(
    db: Db, token: Annotated[str, Header(alias=SESSION_HEADER)] = ""
) -> service.CurrentSession:
    return service.authenticate(db, token)


Current = Annotated[service.CurrentSession, Depends(current_session)]


@router.post("/auth/registrations", status_code=HTTPStatus.ACCEPTED)
def register(body: RegistrationIn, db: Db) -> None:
    service.register(db, full_name=body.full_name, email=body.email, password=body.password)


@router.post("/auth/verification-emails", status_code=HTTPStatus.ACCEPTED)
def resend_verification(body: EmailIn, db: Db) -> None:
    service.resend_verification(db, email=body.email)


@router.post("/auth/email-verifications", status_code=HTTPStatus.NO_CONTENT)
def verify_email(body: TokenIn, db: Db) -> None:
    service.verify_email(db, token=body.token)


@router.post("/auth/sessions", status_code=HTTPStatus.CREATED)
def log_in(body: LoginIn, db: Db) -> SessionOut:
    session = service.log_in(db, email=body.email, password=body.password)
    return SessionOut(token=session.token, expires_at=session.expires_at)


@router.delete("/auth/sessions/current", status_code=HTTPStatus.NO_CONTENT)
def log_out(db: Db, current: Current) -> None:
    service.log_out(db, current)


@router.post("/auth/password-reset-requests", status_code=HTTPStatus.ACCEPTED)
def request_password_reset(body: EmailIn, db: Db) -> None:
    service.request_password_reset(db, email=body.email)


@router.post("/auth/password-resets", status_code=HTTPStatus.CREATED)
def reset_password(body: PasswordResetIn, db: Db) -> SessionOut:
    session = service.reset_password(db, token=body.token, password=body.password)
    return SessionOut(token=session.token, expires_at=session.expires_at)


@router.post("/auth/password-changes", status_code=HTTPStatus.NO_CONTENT)
def change_password(body: PasswordChangeIn, db: Db, current: Current) -> None:
    service.change_password(
        db, current, current_password=body.current_password, new_password=body.new_password
    )


@router.get("/users/me")
def read_current_user(db: Db, current: Current) -> CurrentUserOut:
    name = customers.get_full_name(db, current.user_id)
    return CurrentUserOut(email=current.email, full_name=name)
