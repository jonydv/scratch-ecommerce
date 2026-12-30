from datetime import timedelta, timezone

# Argentina keeps the same offset all year.
STORE_TIMEZONE = timezone(timedelta(hours=-3))
DAYS_IN_WEEK = 7
MAX_FEE_CENTS = 10**9
