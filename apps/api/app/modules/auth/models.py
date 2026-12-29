from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TableWithId
from app.modules.auth.enums import SessionKind


class User(TableWithId):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(unique=True)
    # Empty for accounts that only sign in with Google.
    password_hash: Mapped[str | None]
    email_verified_at: Mapped[datetime | None]


class UserSession(TableWithId):
    __tablename__ = "sessions"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_digest: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]
    kind: Mapped[str] = mapped_column(server_default=SessionKind.CUSTOMER)


class AuthToken(TableWithId):
    """A single-use email link. The token itself is derived from the id and not stored."""

    __tablename__ = "auth_tokens"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    purpose: Mapped[str]
    # Only for an email change: the address waiting to be confirmed.
    new_email: Mapped[str | None]
    # Only to link Google: the account waiting for the password.
    subject: Mapped[str | None]
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class Identity(TableWithId):
    """An account at another provider that opens this one."""

    __tablename__ = "identities"
    __table_args__ = (UniqueConstraint("provider", "subject"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    provider: Mapped[str]
    subject: Mapped[str]


class UserRole(Base):
    __tablename__ = "roles"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str] = mapped_column(primary_key=True)


class StaffChallenge(TableWithId):
    """A sign-in waiting for its emailed code. The code is derived from the id."""

    __tablename__ = "staff_challenges"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[datetime]
    attempts: Mapped[int] = mapped_column(default=0)
    used_at: Mapped[datetime | None]


class Throttle(Base):
    """Attempt counters. The key is a digest, so no email is stored here."""

    __tablename__ = "auth_throttles"

    key: Mapped[str] = mapped_column(primary_key=True)
    attempts: Mapped[int] = mapped_column(default=0)
    window_started_at: Mapped[datetime]
    blocked_until: Mapped[datetime | None]
