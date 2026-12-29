from enum import StrEnum


class IdentityProvider(StrEnum):
    GOOGLE = "google"


class TokenPurpose(StrEnum):
    LINK_GOOGLE = "link_google"
    CHANGE_EMAIL = "change_email"
    VERIFY_EMAIL = "verify_email"
    RESET_PASSWORD = "reset_password"  # noqa: S105  (a purpose, not a password)


class SessionKind(StrEnum):
    """A customer session never reaches the backoffice, whatever roles the person has."""

    CUSTOMER = "customer"
    STAFF = "staff"


class AuthEvent(StrEnum):
    EMAIL_CHANGE_REQUESTED = "auth.email_change_requested"
    NEW_EMAIL_TO_CONFIRM = "auth.new_email_to_confirm"
    EMAIL_CHANGED = "auth.email_changed"
    STAFF_CODE_REQUESTED = "auth.staff_code_requested"
    VERIFICATION_REQUESTED = "auth.verification_requested"
    EMAIL_VERIFIED = "auth.email_verified"
    ALREADY_REGISTERED = "auth.already_registered"
    PASSWORD_RESET_REQUESTED = "auth.password_reset_requested"  # noqa: S105
    PASSWORD_CHANGED = "auth.password_changed"  # noqa: S105


class AuthAction(StrEnum):
    GOOGLE_LINKED = "user.google_linked"
    EMAIL_CHANGED = "user.email_changed"
    ACCOUNT_CLOSED = "user.account_closed"
    ROLES_CHANGED = "user.roles_changed"
    REGISTERED = "user.registered"
    EMAIL_VERIFIED = "user.email_verified"
    LOGGED_IN = "user.logged_in"
    LOGGED_OUT = "user.logged_out"
    PASSWORD_RESET = "user.password_reset"  # noqa: S105
    PASSWORD_CHANGED = "user.password_changed"  # noqa: S105
