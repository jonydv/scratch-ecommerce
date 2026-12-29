"""Staff sign-in with a second factor, and who holds which role."""

import hmac
from dataclasses import dataclass
from datetime import timedelta
from http import HTTPStatus
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.crypto import digest
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, Role, forbidden, require
from app.modules.audit import service as audit
from app.modules.audit.enums import ActorType
from app.modules.auth import passwords, repository, service, throttle
from app.modules.auth.constants import (
    MAX_STAFF_CODE_ATTEMPTS,
    STAFF_CODE_MINUTES,
    STAFF_SESSION_LIFETIME,
)
from app.modules.auth.enums import AuthAction, AuthEvent, SessionKind
from app.modules.auth.models import StaffChallenge, User
from app.modules.customers import service as customers

PAGE_SIZE = 25


@dataclass(frozen=True)
class StaffSession:
    id: UUID
    email: str
    actor: Actor


@dataclass(frozen=True)
class Account:
    id: UUID
    email: str
    full_name: str
    email_verified: bool
    roles: list[Role]


def start_sign_in(db: Session, *, email: str, password: str) -> UUID:
    """First factor. Someone without a role gets the same answer as a wrong password."""
    email = service.normalize_email(email)
    throttle.start_login_attempt(db, email)
    user = repository.find_user_by_email(db, email)
    valid = passwords.verify_password(user.password_hash if user else None, password)
    if not valid or not user or not user.email_verified_at or not repository.roles_of(db, user.id):
        raise service.invalid_credentials()

    throttle.clear_login_attempts(db, email)
    if not throttle.may_send_staff_code(db, email):
        db.commit()
        raise AppError(
            ErrorCode.TOO_MANY_ATTEMPTS, "Wait before trying again", HTTPStatus.TOO_MANY_REQUESTS
        )
    repository.expire_challenges(db, user.id)
    challenge = StaffChallenge(
        user_id=user.id, expires_at=utc_now() + timedelta(minutes=STAFF_CODE_MINUTES)
    )
    db.add(challenge)
    db.flush()
    audit.publish(
        db,
        AuthEvent.STAFF_CODE_REQUESTED,
        {"user_id": str(user.id), "challenge_id": str(challenge.id)},
    )
    db.commit()
    return challenge.id


def _invalid_code() -> AppError:
    return AppError(ErrorCode.INVALID_CODE, "Wrong or expired code", HTTPStatus.UNAUTHORIZED)


def finish_sign_in(db: Session, *, challenge_id: UUID, code: str) -> service.IssuedSession:
    challenge = repository.lock_challenge(db, challenge_id)
    if (
        challenge is None
        or challenge.used_at
        or challenge.expires_at <= utc_now()
        or challenge.attempts >= MAX_STAFF_CODE_ATTEMPTS
    ):
        raise _invalid_code()

    challenge.attempts += 1
    if not hmac.compare_digest(code.encode(), service.staff_code(challenge.id).encode()):
        db.commit()  # the failed attempt counts
        raise _invalid_code()

    challenge.used_at = utc_now()
    if not repository.roles_of(db, challenge.user_id):
        db.commit()
        raise forbidden()
    session = service.open_session(
        db, db.get_one(User, challenge.user_id), SessionKind.STAFF, STAFF_SESSION_LIFETIME
    )
    db.commit()
    return session


def authenticate(db: Session, token: str) -> StaffSession:
    """Roles are read on every request, so taking one away works at once."""
    session = repository.find_session(db, digest(token), SessionKind.STAFF, utc_now())
    if not session:
        raise service.session_expired()
    roles = repository.roles_of(db, session.user_id)
    if not roles:
        raise forbidden()
    email = db.get_one(User, session.user_id).email
    return StaffSession(id=session.id, email=email, actor=Actor(session.user_id, frozenset(roles)))


def list_accounts(db: Session, actor: Actor, *, before: UUID | None) -> tuple[list[Account], bool]:
    """Newest first. The flag says whether there are older ones."""
    require(actor, Permission.MANAGE_USERS)
    users = repository.list_users(db, before=before, limit=PAGE_SIZE + 1)
    page = users[:PAGE_SIZE]
    ids = [user.id for user in page]
    names = customers.get_full_names(db, ids)
    roles = repository.roles_by_user(db, ids)
    accounts = [
        Account(
            id=user.id,
            email=user.email,
            full_name=names.get(user.id, ""),
            email_verified=user.email_verified_at is not None,
            roles=sorted(roles.get(user.id, [])),
        )
        for user in page
    ]
    return accounts, len(users) > PAGE_SIZE


def _replace_roles(db: Session, user: User, roles: set[Role]) -> tuple[set[Role], set[Role]]:
    before = set(repository.roles_of(db, user.id))
    repository.set_roles(db, user.id, roles)
    if not roles:
        repository.revoke_sessions(db, user.id, kind=SessionKind.STAFF)
    return before, roles


def _audit_roles(
    db: Session,
    user_id: UUID,
    change: tuple[set[Role], set[Role]],
    *,
    actor_id: UUID | None,
    actor_type: ActorType,
) -> None:
    before, after = change
    audit.record(
        db,
        action=AuthAction.ROLES_CHANGED,
        entity_type=service.ENTITY,
        entity_id=user_id,
        actor_id=actor_id,
        actor_type=actor_type,
        before={"roles": sorted(before)},
        after={"roles": sorted(after)},
    )


def set_roles(db: Session, actor: Actor, *, user_id: UUID, roles: set[Role]) -> None:
    require(actor, Permission.MANAGE_USERS)
    # Locked, so two administrators cannot remove each other at the same time.
    if actor.user_id not in repository.lock_admins(db):
        raise forbidden()
    if user_id == actor.user_id and Role.ADMIN not in roles:
        raise AppError(
            ErrorCode.CANNOT_REMOVE_OWN_ADMIN,
            "Another administrator has to remove this role",
            HTTPStatus.CONFLICT,
        )
    user = db.get(User, user_id)
    if user is None:
        raise AppError(ErrorCode.NOT_FOUND, "Account not found", HTTPStatus.NOT_FOUND)
    if roles and not user.email_verified_at:
        raise AppError(
            ErrorCode.EMAIL_NOT_VERIFIED, "The account is not verified", HTTPStatus.CONFLICT
        )
    change = _replace_roles(db, user, roles)
    if change[0] != change[1]:
        _audit_roles(db, user_id, change, actor_id=actor.user_id, actor_type=ActorType.PERSON)
    db.commit()


def grant_from_console(db: Session, *, email: str, role: Role) -> None:
    """For the first administrators, by someone with access to the server."""
    user = repository.find_user_by_email(db, service.normalize_email(email))
    if user is None or not user.email_verified_at:
        raise ValueError("The account has to exist and have its email verified")
    change = _replace_roles(db, user, set(repository.roles_of(db, user.id)) | {role})
    _audit_roles(db, user.id, change, actor_id=None, actor_type=ActorType.SYSTEM)
    db.commit()
