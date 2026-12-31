"""The only source of the current time, so that tests can control it."""

from datetime import UTC, datetime, timedelta, timezone

# Argentina keeps the same offset all year.
STORE_TIMEZONE = timezone(timedelta(hours=-3))


def utc_now() -> datetime:
    return datetime.now(UTC)
