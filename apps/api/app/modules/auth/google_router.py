"""HTTP for signing in with Google."""

from http import HTTPStatus

from fastapi import APIRouter

from app.dependencies import Db
from app.modules.auth import google
from app.modules.auth.schemas import (
    GoogleAuthorizationOut,
    GoogleCodeIn,
    GoogleLinkIn,
    GoogleSessionOut,
    ProvidersOut,
    SessionOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/providers")
def read_providers() -> ProvidersOut:
    return ProvidersOut(google=google.is_enabled())


@router.post("/google/authorizations", status_code=HTTPStatus.CREATED)
def start() -> GoogleAuthorizationOut:
    return GoogleAuthorizationOut.model_validate(google.start(), from_attributes=True)


@router.post("/google/sessions", status_code=HTTPStatus.CREATED)
def sign_in(body: GoogleCodeIn, db: Db) -> GoogleSessionOut:
    result = google.sign_in(db, code=body.code, code_verifier=body.code_verifier, nonce=body.nonce)
    session = result.session and SessionOut.model_validate(result.session, from_attributes=True)
    return GoogleSessionOut(session=session, link_token=result.link_token)


@router.post("/google/links", status_code=HTTPStatus.CREATED)
def confirm_link(body: GoogleLinkIn, db: Db) -> SessionOut:
    session = google.confirm_link(db, token=body.token, password=body.password)
    return SessionOut.model_validate(session, from_attributes=True)
