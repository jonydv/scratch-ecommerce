"""Accounts, sessions and email links. Knows nothing about HTTP requests."""

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from http import HTTPStatus
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.crypto import digest, numeric_code, read_signed_id, sign_id
from app.core.errors import AppError, ErrorCode
from app.core.settings import get_settings
from app.modules.audit import service as audit
from app.modules.auth import passwords, repository, throttle
from app.modules.auth.constants import (
    EMAIL_VERIFICATION_HOURS,
    PASSWORD_RESET_MINUTES,
    RESET_PASSWORD_PATH,
    SESSION_LIFETIME,
    SESSION_TOKEN_BYTES,
    STAFF_CODE_DIGITS,
    VERIFY_EMAIL_PATH,
)
from app.modules.auth.enums import AuthAction, AuthEvent, SessionKind, TokenPurpose
from app.modules.auth.models import AuthToken, User, UserSession
from app.modules.customers import service as customers

ENTITY = "user"


@dataclass(frozen=True)
class IssuedSession:
    token: str
    expires_at: datetime


@dataclass(frozen=True)
class CurrentSession:
    id: UUID
    user_id: UUID
    email: str


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _audit(db: Session, action: AuthAction, user_id: UUID) -> None:
    audit.record(db, action=action, entity_type=ENTITY, entity_id=user_id, actor_id=user_id)


def _publish(db: Session, event: AuthEvent, user_id: UUID, **extra: str) -> None:
    audit.publish(db, event, {"user_id": str(user_id), **extra})


def _send_link(
    db: Session, user: User, purpose: TokenPurpose, event: AuthEvent, lifetime: timedelta
) -> None:
    repository.expire_tokens(db, user.id, purpose)
    token = AuthToken(user_id=user.id, purpose=purpose, expires_at=utc_now() + lifetime)
    db.add(token)
    db.flush()
    _publish(db, event, user.id, token_id=str(token.id))


def _send_verification(db: Session, user: User) -> None:
    _send_link(
        db,
        user,
        TokenPurpose.VERIFY_EMAIL,
        AuthEvent.VERIFICATION_REQUESTED,
        timedelta(hours=EMAIL_VERIFICATION_HOURS),
    )


def register(db: Session, *, full_name: str, email: str, password: str) -> None:
    """Behaves the same whether or not the email already has an account."""
    email = normalize_email(email)
    passwords.check_new_password(password)
    password_hash = passwords.hash_password(password)
    user = repository.find_user_by_email(db, email)

    if user and user.email_verified_at:
        if throttle.may_send_email(db, email):
            _publish(db, AuthEvent.ALREADY_REGISTERED, user.id)
        db.commit()
        return

    if not throttle.may_send_email(db, email):
        db.commit()
        return

    if user is None:
        user = User(email=email)
        db.add(user)
    # Nobody has proven they own an unverified address: the latest registration wins.
    user.password_hash = password_hash
    db.flush()
    customers.save_profile(db, user.id, full_name.strip())
    _audit(db, AuthAction.REGISTERED, user.id)
    _send_verification(db, user)
    db.commit()


def resend_verification(db: Session, *, email: str) -> None:
    email = normalize_email(email)
    user = repository.find_user_by_email(db, email)
    if user and not user.email_verified_at and throttle.may_send_email(db, email):
        _send_verification(db, user)
    db.commit()


def _invalid_link() -> AppError:
    return AppError(
        ErrorCode.INVALID_OR_EXPIRED_LINK, "Link is invalid or expired", HTTPStatus.BAD_REQUEST
    )


def _use_link(db: Session, purpose: TokenPurpose, token: str) -> User:
    token_id = read_signed_id(purpose, token)
    user_id = token_id and repository.consume_token(db, token_id, purpose, utc_now())
    if not user_id:
        raise _invalid_link()
    return db.get_one(User, user_id)


def _mark_verified(db: Session, user: User) -> None:
    if user.email_verified_at:
        return
    user.email_verified_at = utc_now()
    _audit(db, AuthAction.EMAIL_VERIFIED, user.id)
    _publish(db, AuthEvent.EMAIL_VERIFIED, user.id)


def verify_email(db: Session, *, token: str) -> None:
    _mark_verified(db, _use_link(db, TokenPurpose.VERIFY_EMAIL, token))
    db.commit()


def open_session(
    db: Session,
    user: User,
    kind: SessionKind = SessionKind.CUSTOMER,
    lifetime: timedelta = SESSION_LIFETIME,
) -> IssuedSession:
    token = secrets.token_urlsafe(SESSION_TOKEN_BYTES)
    expires_at = utc_now() + lifetime
    db.add(
        UserSession(user_id=user.id, token_digest=digest(token), kind=kind, expires_at=expires_at)
    )
    _audit(db, AuthAction.LOGGED_IN, user.id)
    return IssuedSession(token=token, expires_at=expires_at)


def invalid_credentials() -> AppError:
    return AppError(
        ErrorCode.INVALID_CREDENTIALS, "Wrong email or password", HTTPStatus.UNAUTHORIZED
    )


def log_in(db: Session, *, email: str, password: str) -> IssuedSession:
    email = normalize_email(email)
    throttle.start_login_attempt(db, email)
    user = repository.find_user_by_email(db, email)
    if not passwords.verify_password(user.password_hash if user else None, password) or not user:
        raise invalid_credentials()

    throttle.clear_login_attempts(db, email)
    # Checked after the password, so only its owner learns that the account is unverified.
    if not user.email_verified_at:
        db.commit()
        raise AppError(ErrorCode.EMAIL_NOT_VERIFIED, "Email is not verified", HTTPStatus.FORBIDDEN)
    session = open_session(db, user)
    db.commit()
    return session


def session_expired() -> AppError:
    return AppError(ErrorCode.SESSION_EXPIRED, "Sign in again", HTTPStatus.UNAUTHORIZED)


def authenticate(db: Session, token: str) -> CurrentSession:
    session = repository.find_session(db, digest(token), SessionKind.CUSTOMER, utc_now())
    if not session:
        raise session_expired()
    user = db.get_one(User, session.user_id)
    return CurrentSession(id=session.id, user_id=user.id, email=user.email)


def revoke_session(db: Session, session_id: UUID, user_id: UUID) -> None:
    db.get_one(UserSession, session_id).revoked_at = utc_now()
    _audit(db, AuthAction.LOGGED_OUT, user_id)
    db.commit()


def log_out(db: Session, current: CurrentSession) -> None:
    revoke_session(db, current.id, current.user_id)


def staff_code(challenge_id: UUID) -> str:
    return numeric_code("staff_code", challenge_id, STAFF_CODE_DIGITS)


def request_password_reset(db: Session, *, email: str) -> None:
    """Also lets a Google account add a password. Says nothing about whether it exists."""
    email = normalize_email(email)
    user = repository.find_user_by_email(db, email)
    if user and throttle.may_send_email(db, email):
        _send_link(
            db,
            user,
            TokenPurpose.RESET_PASSWORD,
            AuthEvent.PASSWORD_RESET_REQUESTED,
            timedelta(minutes=PASSWORD_RESET_MINUTES),
        )
    db.commit()


def reset_password(db: Session, *, token: str, password: str) -> IssuedSession:
    # Checked first, so a rejected password does not burn the link.
    passwords.check_new_password(password)
    user = _use_link(db, TokenPurpose.RESET_PASSWORD, token)
    user.password_hash = passwords.hash_password(password)
    repository.revoke_sessions(db, user.id)
    throttle.clear_login_attempts(db, user.email)
    _mark_verified(db, user)  # receiving the link proves the address
    _audit(db, AuthAction.PASSWORD_RESET, user.id)
    _publish(db, AuthEvent.PASSWORD_CHANGED, user.id)
    session = open_session(db, user)
    db.commit()
    return session


def change_password(
    db: Session, current: CurrentSession, *, current_password: str, new_password: str
) -> None:
    throttle.start_login_attempt(db, current.email)
    user = db.get_one(User, current.user_id)
    if not passwords.verify_password(user.password_hash, current_password):
        raise invalid_credentials()
    throttle.clear_login_attempts(db, current.email)
    passwords.check_new_password(new_password)
    user.password_hash = passwords.hash_password(new_password)
    repository.revoke_sessions(db, user.id, keep=current.id)
    _audit(db, AuthAction.PASSWORD_CHANGED, user.id)
    _publish(db, AuthEvent.PASSWORD_CHANGED, user.id)
    db.commit()


def get_email(db: Session, user_id: UUID) -> str:
    return db.get_one(User, user_id).email


def build_link(purpose: TokenPurpose, token_id: UUID) -> str:
    paths = {
        TokenPurpose.VERIFY_EMAIL: VERIFY_EMAIL_PATH,
        TokenPurpose.RESET_PASSWORD: RESET_PASSWORD_PATH,
    }
    query = urlencode({"token": sign_id(purpose, token_id)})
    return f"{str(get_settings().site_url).rstrip('/')}{paths[purpose]}?{query}"
