from datetime import timedelta, timezone

# Argentina keeps the same offset all year.
STORE_TIMEZONE = timezone(timedelta(hours=-3))
DAYS_IN_WEEK = 7
# How far ahead a delivery day is looked for, past any run of closed days.
MAX_DAYS_AHEAD = 60
MAX_FEE_CENTS = 10**9
