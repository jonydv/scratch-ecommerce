"""Limits on login attempts and on the emails one address can trigger."""

from datetime import timedelta
from http import HTTPStatus

from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.crypto import keyed_digest
from app.core.errors import AppError, ErrorCode
from app.modules.auth import repository
from app.modules.auth.constants import (
    EMAIL_WINDOW,
    LOGIN_ATTEMPT_WINDOW,
    LOGIN_BASE_DELAY_SECONDS,
    LOGIN_MAX_DELAY_SECONDS,
    MAX_EMAILS_PER_WINDOW,
    MAX_LOGIN_ATTEMPTS,
    MAX_STAFF_CODES_PER_WINDOW,
)


def login_key(email: str) -> str:
    return keyed_digest(f"login:{email}")


def start_login_attempt(db: Session, email: str) -> None:
    """Counts the attempt before the password is checked, then commits it.

    Works the same for unknown emails, so the response does not reveal which accounts exist.
    """
    now = utc_now()
    throttle = repository.lock_throttle(db, login_key(email), now)
    if throttle.blocked_until and throttle.blocked_until > now:
        db.commit()
        raise AppError(
            ErrorCode.TOO_MANY_ATTEMPTS, "Wait before trying again", HTTPStatus.TOO_MANY_REQUESTS
        )
    if now - throttle.window_started_at > LOGIN_ATTEMPT_WINDOW:
        throttle.attempts, throttle.window_started_at = 0, now
    throttle.attempts += 1
    excess = throttle.attempts - MAX_LOGIN_ATTEMPTS
    if excess >= 0:
        delay = min(LOGIN_BASE_DELAY_SECONDS * 2 ** min(excess, 10), LOGIN_MAX_DELAY_SECONDS)
        throttle.blocked_until = now + timedelta(seconds=delay)
    db.commit()


def clear_login_attempts(db: Session, email: str) -> None:
    throttle = repository.lock_throttle(db, login_key(email), utc_now())
    throttle.attempts, throttle.blocked_until = 0, None


def may_send_email(db: Session, email: str) -> bool:
    return _count_send(db, f"email:{email}", MAX_EMAILS_PER_WINDOW)


def may_send_staff_code(db: Session, email: str) -> bool:
    return _count_send(db, f"staff-code:{email}", MAX_STAFF_CODES_PER_WINDOW)


def may_try(db: Session, name: str, limit: int) -> bool:
    return _count_send(db, name, limit)


def _count_send(db: Session, name: str, limit: int) -> bool:
    now = utc_now()
    throttle = repository.lock_throttle(db, keyed_digest(name), now)
    if now - throttle.window_started_at > EMAIL_WINDOW:
        throttle.attempts, throttle.window_started_at = 0, now
    if throttle.attempts >= limit:
        return False
    throttle.attempts += 1
    return True
