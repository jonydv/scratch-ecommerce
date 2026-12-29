"""Database access for the auth tables."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.modules.auth.models import AuthToken, Throttle, User, UserSession


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def find_session(db: Session, token_digest: str, now: datetime) -> UserSession | None:
    return db.scalar(
        select(UserSession).where(
            UserSession.token_digest == token_digest,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
    )


def revoke_sessions(db: Session, user_id: UUID, *, keep: UUID | None = None) -> None:
    query = update(UserSession).where(
        UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
    )
    if keep:
        query = query.where(UserSession.id != keep)
    db.execute(query.values(revoked_at=utc_now()))


def expire_tokens(db: Session, user_id: UUID, purpose: str) -> None:
    """A new link makes the older ones useless."""
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user_id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
        .values(used_at=utc_now())
    )


def consume_token(db: Session, token_id: UUID, purpose: str, now: datetime) -> UUID | None:
    """Marks the token as used in one statement, so two requests cannot both use it."""
    return db.scalar(
        update(AuthToken)
        .where(
            AuthToken.id == token_id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
            AuthToken.expires_at > now,
        )
        .values(used_at=now)
        .returning(AuthToken.user_id)
    )


def lock_throttle(db: Session, key: str, now: datetime) -> Throttle:
    """Returns the counter locked until commit, so parallel attempts are counted one by one."""
    db.execute(
        insert(Throttle).values(key=key, attempts=0, window_started_at=now).on_conflict_do_nothing()
    )
    return db.execute(select(Throttle).where(Throttle.key == key).with_for_update()).scalar_one()
