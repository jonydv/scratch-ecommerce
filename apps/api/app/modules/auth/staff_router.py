"""HTTP for the backoffice: staff sign-in, accounts and roles."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentStaff, Db
from app.modules.auth import service, staff
from app.modules.auth.schemas import (
    AccountOut,
    AccountPageOut,
    ChallengeOut,
    CodeIn,
    LoginIn,
    RolesIn,
    SessionOut,
    StaffUserOut,
)
from app.modules.customers import service as customers

router = APIRouter(prefix="/staff", tags=["staff"])


@router.post("/auth/challenges", status_code=HTTPStatus.CREATED)
def start_sign_in(body: LoginIn, db: Db) -> ChallengeOut:
    challenge_id = staff.start_sign_in(db, email=body.email, password=body.password)
    return ChallengeOut(challenge_id=challenge_id)


@router.post("/auth/sessions", status_code=HTTPStatus.CREATED)
def finish_sign_in(body: CodeIn, db: Db) -> SessionOut:
    session = staff.finish_sign_in(db, challenge_id=body.challenge_id, code=body.code)
    return SessionOut(token=session.token, expires_at=session.expires_at)


@router.delete("/auth/sessions/current", status_code=HTTPStatus.NO_CONTENT)
def log_out(db: Db, current: CurrentStaff) -> None:
    service.revoke_session(db, current.id, current.actor.user_id)


@router.get("/me")
def read_staff_user(db: Db, current: CurrentStaff) -> StaffUserOut:
    return StaffUserOut(
        id=current.actor.user_id,
        email=current.email,
        full_name=customers.get_full_name(db, current.actor.user_id),
        roles=sorted(current.actor.roles),
        permissions=sorted(current.actor.permissions),
    )


@router.get("/users")
def list_users(db: Db, current: CurrentStaff, before: UUID | None = None) -> AccountPageOut:
    accounts, has_more = staff.list_accounts(db, current.actor, before=before)
    return AccountPageOut(
        items=[AccountOut.model_validate(account, from_attributes=True) for account in accounts],
        next_cursor=accounts[-1].id if has_more else None,
    )


@router.put("/users/{user_id}/roles", status_code=HTTPStatus.NO_CONTENT)
def set_roles(user_id: UUID, body: RolesIn, db: Db, current: CurrentStaff) -> None:
    staff.set_roles(db, current.actor, user_id=user_id, roles=set(body.roles))
