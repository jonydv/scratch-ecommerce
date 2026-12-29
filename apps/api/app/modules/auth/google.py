"""Accounts that sign in with Google. They are identified by `sub`, never by the email."""

import secrets
from dataclasses import dataclass
from datetime import timedelta
from http import HTTPStatus

from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.crypto import read_signed_id, sign_id
from app.core.errors import AppError, ErrorCode
from app.integrations.google import GoogleClient, GoogleError, GoogleIdentity, get_google_client
from app.modules.audit import service as audit
from app.modules.auth import passwords, repository, service, throttle
from app.modules.auth.constants import GOOGLE_LINK_MINUTES, GOOGLE_SECRET_BYTES
from app.modules.auth.enums import AuthAction, AuthEvent, IdentityProvider, TokenPurpose
from app.modules.auth.models import AuthToken, Identity, User
from app.modules.customers import service as customers


@dataclass(frozen=True)
class Authorization:
    url: str
    state: str
    nonce: str
    code_verifier: str


@dataclass(frozen=True)
class GoogleResult:
    """Either a session, or a token to link an existing account with its password."""

    session: service.IssuedSession | None = None
    link_token: str | None = None


def is_enabled() -> bool:
    return get_google_client() is not None


def _client() -> GoogleClient:
    client = get_google_client()
    if client is None:
        raise AppError(ErrorCode.NOT_FOUND, "Google sign-in is not set up", HTTPStatus.NOT_FOUND)
    return client


def _failed() -> AppError:
    return AppError(
        ErrorCode.GOOGLE_SIGN_IN_FAILED, "Google sign-in failed", HTTPStatus.UNAUTHORIZED
    )


def start() -> Authorization:
    """The caller keeps the three secrets with the browser and compares the state."""
    state, nonce, code_verifier = (secrets.token_urlsafe(GOOGLE_SECRET_BYTES) for _ in range(3))
    url = _client().authorization_url(state=state, nonce=nonce, code_verifier=code_verifier)
    return Authorization(url=url, state=state, nonce=nonce, code_verifier=code_verifier)


def _link(db: Session, user: User, subject: str) -> None:
    db.add(Identity(user_id=user.id, provider=IdentityProvider.GOOGLE, subject=subject))
    audit.record(
        db,
        action=AuthAction.GOOGLE_LINKED,
        entity_type=service.ENTITY,
        entity_id=user.id,
        actor_id=user.id,
    )


def _create_or_claim(db: Session, identity: GoogleIdentity, user: User | None) -> User:
    """A new account, or an unverified one that nobody had proven to own."""
    if user is None:
        user = User(email=service.normalize_email(identity.email))
        db.add(user)
    else:
        # Whoever registered it never proved the address: their password goes.
        user.password_hash = None
        repository.expire_tokens(db, user.id, TokenPurpose.VERIFY_EMAIL)
    user.email_verified_at = utc_now()
    db.flush()
    customers.save_profile(db, user.id, identity.name.strip() or user.email.split("@")[0])
    audit.record(
        db,
        action=AuthAction.REGISTERED,
        entity_type=service.ENTITY,
        entity_id=user.id,
        actor_id=user.id,
    )
    audit.publish(db, AuthEvent.EMAIL_VERIFIED, {"user_id": str(user.id)})
    return user


def _ask_password(db: Session, user: User, subject: str) -> str:
    repository.expire_tokens(db, user.id, TokenPurpose.LINK_GOOGLE)
    token = AuthToken(
        user_id=user.id,
        purpose=TokenPurpose.LINK_GOOGLE,
        subject=subject,
        expires_at=utc_now() + timedelta(minutes=GOOGLE_LINK_MINUTES),
    )
    db.add(token)
    db.flush()
    return sign_id(TokenPurpose.LINK_GOOGLE, token.id)


def sign_in(db: Session, *, code: str, code_verifier: str, nonce: str) -> GoogleResult:
    try:
        identity = _client().exchange(code=code, code_verifier=code_verifier, nonce=nonce)
    except GoogleError as error:
        raise _failed() from error

    known = repository.find_identity(db, IdentityProvider.GOOGLE, identity.subject)
    if known:
        session = service.open_session(db, db.get_one(User, known.user_id))
        db.commit()
        return GoogleResult(session=session)

    if not identity.email_verified:
        raise _failed()
    user = repository.find_user_by_email(db, service.normalize_email(identity.email))
    if user and user.email_verified_at:
        # Linked only once the person shows the password of the existing account.
        if not user.password_hash:
            raise _failed()
        link_token = _ask_password(db, user, identity.subject)
        db.commit()
        return GoogleResult(link_token=link_token)

    user = _create_or_claim(db, identity, user)
    _link(db, user, identity.subject)
    session = service.open_session(db, user)
    db.commit()
    return GoogleResult(session=session)


def _invalid_link() -> AppError:
    return AppError(
        ErrorCode.INVALID_OR_EXPIRED_LINK, "Link is invalid or expired", HTTPStatus.BAD_REQUEST
    )


def confirm_link(db: Session, *, token: str, password: str) -> service.IssuedSession:
    token_id = read_signed_id(TokenPurpose.LINK_GOOGLE, token)
    pending = db.get(AuthToken, token_id) if token_id else None
    if not pending or pending.used_at or pending.expires_at <= utc_now() or not pending.subject:
        raise _invalid_link()

    user = db.get_one(User, pending.user_id)
    throttle.start_login_attempt(db, user.email)
    if not passwords.verify_password(user.password_hash, password):
        raise service.invalid_credentials()
    throttle.clear_login_attempts(db, user.email)
    if not repository.consume_token(db, pending.id, TokenPurpose.LINK_GOOGLE, utc_now()):
        raise _invalid_link()
    _link(db, user, pending.subject)
    session = service.open_session(db, user)
    db.commit()
    return session
