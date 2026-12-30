from datetime import timedelta, timezone

# Argentina keeps the same offset all year.
STORE_TIMEZONE = timezone(timedelta(hours=-3))
DAYS_IN_WEEK = 7
# How far ahead a delivery day is looked for, past any run of closed days.
MAX_DAYS_AHEAD = 60
# Provisional, to be reviewed: from this local hour on, tomorrow's run is closed.
DELIVERY_CUTOFF_HOUR = 18
MAX_FEE_CENTS = 10**9
