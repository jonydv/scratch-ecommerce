from datetime import timedelta, timezone

# Argentina keeps the same offset all year.
STORE_TIMEZONE = timezone(timedelta(hours=-3))
