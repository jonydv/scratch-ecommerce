from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TableWithId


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


class AuthToken(TableWithId):
    """A single-use email link. The token itself is derived from the id and not stored."""

    __tablename__ = "auth_tokens"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    purpose: Mapped[str]
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class Throttle(Base):
    """Attempt counters. The key is a digest, so no email is stored here."""

    __tablename__ = "auth_throttles"

    key: Mapped[str] = mapped_column(primary_key=True)
    attempts: Mapped[int] = mapped_column(default=0)
    window_started_at: Mapped[datetime]
    blocked_until: Mapped[datetime | None]
