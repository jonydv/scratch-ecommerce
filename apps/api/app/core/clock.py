"""The only source of the current time, so that tests can control it."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)
