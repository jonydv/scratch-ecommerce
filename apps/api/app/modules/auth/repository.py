"""Database access for the auth tables."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.permissions import Role
from app.modules.auth.models import (
    AuthToken,
    Identity,
    StaffChallenge,
    Throttle,
    User,
    UserRole,
    UserSession,
)


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def find_session(db: Session, token_digest: str, kind: str, now: datetime) -> UserSession | None:
    return db.scalar(
        select(UserSession).where(
            UserSession.token_digest == token_digest,
            UserSession.kind == kind,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
    )


def revoke_sessions(
    db: Session, user_id: UUID, *, keep: UUID | None = None, kind: str | None = None
) -> None:
    query = update(UserSession).where(
        UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
    )
    if keep:
        query = query.where(UserSession.id != keep)
    if kind:
        query = query.where(UserSession.kind == kind)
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


def roles_of(db: Session, user_id: UUID) -> list[Role]:
    query = select(UserRole.role).where(UserRole.user_id == user_id)
    return [Role(role) for role in db.scalars(query)]


def roles_by_user(db: Session, user_ids: list[UUID]) -> dict[UUID, list[Role]]:
    found: dict[UUID, list[Role]] = {}
    for row in db.scalars(select(UserRole).where(UserRole.user_id.in_(user_ids))):
        found.setdefault(row.user_id, []).append(Role(row.role))
    return found


def set_roles(db: Session, user_id: UUID, roles: set[Role]) -> None:
    db.execute(delete(UserRole).where(UserRole.user_id == user_id))
    db.add_all([UserRole(user_id=user_id, role=role) for role in roles])


def lock_admins(db: Session) -> set[UUID]:
    """Ids of the administrators, locked until the transaction ends."""
    query = select(UserRole.user_id).where(UserRole.role == Role.ADMIN).with_for_update()
    return set(db.scalars(query))


def list_users(db: Session, *, before: UUID | None, limit: int) -> list[User]:
    """Ids are time ordered, so they work as the cursor."""
    query = select(User).order_by(User.id.desc()).limit(limit)
    if before:
        query = query.where(User.id < before)
    return list(db.scalars(query))


def lock_challenge(db: Session, challenge_id: UUID) -> StaffChallenge | None:
    return db.get(StaffChallenge, challenge_id, with_for_update=True)


def expire_challenges(db: Session, user_id: UUID) -> None:
    db.execute(
        update(StaffChallenge)
        .where(StaffChallenge.user_id == user_id, StaffChallenge.used_at.is_(None))
        .values(used_at=utc_now())
    )


def find_identity(db: Session, provider: str, subject: str) -> Identity | None:
    return db.scalar(
        select(Identity).where(Identity.provider == provider, Identity.subject == subject)
    )


def delete_user(db: Session, user_id: UUID) -> None:
    """Removes the account and everything that only served to use it."""
    for model in (AuthToken, UserSession, StaffChallenge, UserRole, Identity):
        db.execute(delete(model).where(model.user_id == user_id))
    db.execute(delete(User).where(User.id == user_id))
