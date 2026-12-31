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
    CHANGE_EMAIL_PATH,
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


def _send_link(  # noqa: PLR0913
    db: Session,
    user: User,
    purpose: TokenPurpose,
    event: AuthEvent,
    lifetime: timedelta,
    *,
    new_email: str | None = None,
) -> None:
    repository.expire_tokens(db, user.id, purpose)
    token = AuthToken(
        user_id=user.id, purpose=purpose, new_email=new_email, expires_at=utc_now() + lifetime
    )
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


def _use_link(db: Session, purpose: TokenPurpose, token: str) -> tuple[User, AuthToken]:
    token_id = read_signed_id(purpose, token)
    if not token_id or not repository.consume_token(db, token_id, purpose, utc_now()):
        raise _invalid_link()
    used = db.get_one(AuthToken, token_id)
    return db.get_one(User, used.user_id), used


def _mark_verified(db: Session, user: User) -> None:
    if user.email_verified_at:
        return
    user.email_verified_at = utc_now()
    _audit(db, AuthAction.EMAIL_VERIFIED, user.id)
    _publish(db, AuthEvent.EMAIL_VERIFIED, user.id)


def verify_email(db: Session, *, token: str) -> None:
    user, _ = _use_link(db, TokenPurpose.VERIFY_EMAIL, token)
    _mark_verified(db, user)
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
    user, _ = _use_link(db, TokenPurpose.RESET_PASSWORD, token)
    # Whoever had the old password may have asked to move the account.
    repository.expire_tokens(db, user.id, TokenPurpose.CHANGE_EMAIL)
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
    repository.expire_tokens(db, user.id, TokenPurpose.CHANGE_EMAIL)
    _audit(db, AuthAction.PASSWORD_CHANGED, user.id)
    _publish(db, AuthEvent.PASSWORD_CHANGED, user.id)
    db.commit()


def _confirm_password(db: Session, current: CurrentSession, password: str) -> User:
    """Asked again before changes that a stolen session should not be able to make."""
    throttle.start_login_attempt(db, current.email)
    user = db.get_one(User, current.user_id)
    if not passwords.verify_password(user.password_hash, password):
        raise invalid_credentials()
    throttle.clear_login_attempts(db, current.email)
    return user


def request_email_change(
    db: Session, current: CurrentSession, *, new_email: str, password: str
) -> None:
    """Answers the same whether or not the new address belongs to another account."""
    user = _confirm_password(db, current, password)
    new_email = normalize_email(new_email)
    if new_email != user.email and throttle.may_send_email(db, new_email):
        _publish(db, AuthEvent.EMAIL_CHANGE_REQUESTED, user.id)
        owner = repository.find_user_by_email(db, new_email)
        if owner:
            _publish(db, AuthEvent.ALREADY_REGISTERED, owner.id)
        else:
            _send_link(
                db,
                user,
                TokenPurpose.CHANGE_EMAIL,
                AuthEvent.NEW_EMAIL_TO_CONFIRM,
                timedelta(hours=EMAIL_VERIFICATION_HOURS),
                new_email=new_email,
            )
    db.commit()


def confirm_email_change(db: Session, *, token: str) -> None:
    user, used = _use_link(db, TokenPurpose.CHANGE_EMAIL, token)
    if not used.new_email or repository.find_user_by_email(db, used.new_email):
        raise _invalid_link()
    user.email = used.new_email
    # Links sent to the old address stop working, and so do open sessions.
    repository.expire_tokens(db, user.id, TokenPurpose.RESET_PASSWORD)
    repository.revoke_sessions(db, user.id)
    _audit(db, AuthAction.EMAIL_CHANGED, user.id)
    _publish(db, AuthEvent.EMAIL_CHANGED, user.id)
    db.commit()


def close_account(db: Session, current: CurrentSession, *, password: str) -> None:
    """Deletes the personal data. Sales records, once they exist, keep their own copy."""
    user = _confirm_password(db, current, password)
    if repository.roles_of(db, user.id):
        raise AppError(
            ErrorCode.STAFF_ACCOUNT_CANNOT_BE_CLOSED,
            "Remove the staff roles first",
            HTTPStatus.CONFLICT,
        )
    _audit(db, AuthAction.ACCOUNT_CLOSED, user.id)
    customers.delete_profile(db, user.id)
    repository.delete_user(db, user.id)
    db.commit()


def find_email(db: Session, user_id: UUID) -> str | None:
    """None once the account is closed."""
    user = db.get(User, user_id)
    return user.email if user else None


def get_new_email(db: Session, token_id: UUID) -> str | None:
    token = db.get(AuthToken, token_id)
    return token.new_email if token else None


def build_link(purpose: TokenPurpose, token_id: UUID) -> str:
    paths = {
        TokenPurpose.VERIFY_EMAIL: VERIFY_EMAIL_PATH,
        TokenPurpose.CHANGE_EMAIL: CHANGE_EMAIL_PATH,
        TokenPurpose.RESET_PASSWORD: RESET_PASSWORD_PATH,
    }
    query = urlencode({"token": sign_id(purpose, token_id)})
    return f"{str(get_settings().site_url).rstrip('/')}{paths[purpose]}?{query}"


def count_attempt(db: Session, name: str, limit: int) -> bool:
    """Limits how often something anonymous can be tried. The caller commits."""
    return throttle.may_try(db, name, limit)
