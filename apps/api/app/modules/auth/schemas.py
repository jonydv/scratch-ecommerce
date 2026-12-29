from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.core.permissions import Permission, Role
from app.modules.auth.constants import STAFF_CODE_DIGITS

# Bounds the work of hashing; the real policy is checked by the service.
MAX_SUBMITTED_PASSWORD_LENGTH = 1024
MAX_NAME_LENGTH = 120
MAX_TOKEN_LENGTH = 200

Password = Annotated[str, Field(min_length=1, max_length=MAX_SUBMITTED_PASSWORD_LENGTH)]
LinkToken = Annotated[str, Field(min_length=1, max_length=MAX_TOKEN_LENGTH)]
FullName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_NAME_LENGTH)
]


class RegistrationIn(BaseModel):
    full_name: FullName
    email: EmailStr
    password: Password


class EmailIn(BaseModel):
    email: EmailStr


class TokenIn(BaseModel):
    token: LinkToken


class LoginIn(BaseModel):
    email: EmailStr
    password: Password


class PasswordResetIn(BaseModel):
    token: LinkToken
    password: Password


class PasswordChangeIn(BaseModel):
    current_password: Password
    new_password: Password


class SessionOut(BaseModel):
    token: str
    expires_at: datetime


class CurrentUserOut(BaseModel):
    email: str
    full_name: str


class ChallengeOut(BaseModel):
    challenge_id: UUID


class CodeIn(BaseModel):
    challenge_id: UUID
    code: Annotated[str, Field(pattern=rf"^\d{{{STAFF_CODE_DIGITS}}}$")]


class RolesIn(BaseModel):
    roles: list[Role]


class StaffUserOut(BaseModel):
    id: UUID
    email: str
    full_name: str
    roles: list[Role]
    permissions: list[Permission]


class AccountOut(BaseModel):
    id: UUID
    email: str
    full_name: str
    email_verified: bool
    roles: list[Role]


class AccountPageOut(BaseModel):
    items: list[AccountOut]
    next_cursor: UUID | None


class EmailChangeRequestIn(BaseModel):
    new_email: EmailStr
    password: Password


class AccountClosureIn(BaseModel):
    password: Password


class ProvidersOut(BaseModel):
    google: bool


class GoogleAuthorizationOut(BaseModel):
    url: str
    state: str
    nonce: str
    code_verifier: str


class GoogleCodeIn(BaseModel):
    code: Annotated[str, Field(min_length=1, max_length=2048)]
    code_verifier: LinkToken
    nonce: LinkToken


class GoogleSessionOut(BaseModel):
    """A session, or else the token to link an existing account."""

    session: SessionOut | None
    link_token: str | None


class GoogleLinkIn(BaseModel):
    token: LinkToken
    password: Password
