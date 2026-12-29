"""Have I Been Pwned range API: only 5 characters of a SHA-1 digest leave the server."""

import logging
from functools import lru_cache
from hashlib import sha1
from typing import Protocol

import httpx2

logger = logging.getLogger(__name__)

RANGE_URL = "https://api.pwnedpasswords.com/range/"
PREFIX_LENGTH = 5
TIMEOUT_SECONDS = 3


class BreachedPasswordChecker(Protocol):
    def is_breached(self, password: str) -> bool: ...


class PwnedPasswordsChecker:
    def is_breached(self, password: str) -> bool:
        fingerprint = sha1(password.encode(), usedforsecurity=False).hexdigest().upper()
        prefix, suffix = fingerprint[:PREFIX_LENGTH], fingerprint[PREFIX_LENGTH:]
        try:
            response = httpx2.get(
                RANGE_URL + prefix, headers={"Add-Padding": "true"}, timeout=TIMEOUT_SECONDS
            )
            response.raise_for_status()
        except httpx2.HTTPError as error:
            # An outage of a third party must not stop people from registering.
            logger.warning("Breached password check unavailable: %s", type(error).__name__)
            return False
        # Padding lines carry a count of 0.
        return any(
            line.startswith(f"{suffix}:") and not line.endswith(":0")
            for line in response.text.splitlines()
        )


@lru_cache
def get_breached_password_checker() -> BreachedPasswordChecker:
    return PwnedPasswordsChecker()
