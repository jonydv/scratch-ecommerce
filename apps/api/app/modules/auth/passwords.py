"""Argon2id hashing and the password policy."""

from functools import lru_cache
from http import HTTPStatus

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from app.core.errors import AppError, ErrorCode
from app.integrations.breached_passwords import get_breached_password_checker
from app.modules.auth.constants import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH

_hasher = PasswordHasher()  # Argon2id by default


def hash_password(password: str) -> str:
    return _hasher.hash(password)


@lru_cache
def _dummy_hash() -> str:
    return hash_password("no account has this password")


def verify_password(password_hash: str | None, password: str) -> bool:
    """Takes the same time with or without an account, so it does not reveal which exist."""
    try:
        _hasher.verify(password_hash or _dummy_hash(), password)
    except VerificationError:
        return False
    return password_hash is not None


def _reject(code: ErrorCode, message: str) -> AppError:
    return AppError(code, message, HTTPStatus.UNPROCESSABLE_ENTITY)


def check_new_password(password: str) -> None:
    """No symbol rules and no periodic changes: length and known leaks only."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise _reject(ErrorCode.PASSWORD_TOO_SHORT, "Password is too short")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise _reject(ErrorCode.PASSWORD_TOO_LONG, "Password is too long")
    if get_breached_password_checker().is_breached(password):
        raise _reject(ErrorCode.PASSWORD_BREACHED, "Password appears in known leaks")
