"""Signed identifiers for email links, and digests of secrets that get stored."""

import hmac
from hashlib import sha256
from uuid import UUID

from app.core.settings import get_settings


def digest(value: str) -> str:
    """For random high-entropy secrets, which need no slow hash."""
    return sha256(value.encode()).hexdigest()


def keyed_digest(value: str) -> str:
    """For guessable values such as emails: without the key they cannot be recovered."""
    key = get_settings().session_secret.get_secret_value().encode()
    return hmac.new(key, value.encode(), sha256).hexdigest()


def sign_id(purpose: str, identifier: UUID) -> str:
    """A link token that can be rebuilt from its id, so it is never stored or queued."""
    return f"{identifier.hex}.{keyed_digest(f'{purpose}:{identifier.hex}')}"


def read_signed_id(purpose: str, token: str) -> UUID | None:
    identifier, _, _ = token.partition(".")
    try:
        parsed = UUID(hex=identifier)
    except ValueError:
        return None
    expected = sign_id(purpose, parsed)
    return parsed if hmac.compare_digest(expected.encode(), token.encode()) else None
