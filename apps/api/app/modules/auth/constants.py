"""Initial values from docs/plan/02-architecture.md."""

from datetime import timedelta

CUSTOMER_SESSION_DAYS = 30
EMAIL_VERIFICATION_HOURS = 24
PASSWORD_RESET_MINUTES = 30
MAX_LOGIN_ATTEMPTS = 5

SESSION_LIFETIME = timedelta(days=CUSTOMER_SESSION_DAYS)

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128

LOGIN_BASE_DELAY_SECONDS = 30
LOGIN_MAX_DELAY_SECONDS = 15 * 60
# Failures older than this no longer count.
LOGIN_ATTEMPT_WINDOW = timedelta(hours=1)

MAX_EMAILS_PER_WINDOW = 3
EMAIL_WINDOW = timedelta(hours=1)

SESSION_TOKEN_BYTES = 32

VERIFY_EMAIL_PATH = "/verificar-email"
RESET_PASSWORD_PATH = "/nueva-contrasena"  # noqa: S105  (a page address)
