from enum import StrEnum


class TokenPurpose(StrEnum):
    VERIFY_EMAIL = "verify_email"
    RESET_PASSWORD = "reset_password"  # noqa: S105  (a purpose, not a password)


class AuthEvent(StrEnum):
    VERIFICATION_REQUESTED = "auth.verification_requested"
    EMAIL_VERIFIED = "auth.email_verified"
    ALREADY_REGISTERED = "auth.already_registered"
    PASSWORD_RESET_REQUESTED = "auth.password_reset_requested"  # noqa: S105
    PASSWORD_CHANGED = "auth.password_changed"  # noqa: S105


class AuthAction(StrEnum):
    REGISTERED = "user.registered"
    EMAIL_VERIFIED = "user.email_verified"
    LOGGED_IN = "user.logged_in"
    LOGGED_OUT = "user.logged_out"
    PASSWORD_RESET = "user.password_reset"  # noqa: S105
    PASSWORD_CHANGED = "user.password_changed"  # noqa: S105
