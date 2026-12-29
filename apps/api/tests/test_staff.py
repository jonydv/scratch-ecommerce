"""Staff sign-in, roles and the audit log, against the same real database."""

import re
from collections.abc import Callable
from datetime import timedelta
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.dependencies import SESSION_HEADER
from app.main import API_PREFIX
from app.modules.auth import staff
from tests.helpers import (
    EMAIL,
    PASSWORD,
    Outbox,
    log_in,
    me,
    post,
    register,
)

OTHER = "beto@example.com"


def account(client: TestClient, outbox: Outbox, email: str) -> None:
    register(client, email=email)
    post(client, "/auth/email-verifications", {"token": outbox.token()})


def grant(engine: Engine, email: str, role: Role = Role.ADMIN) -> None:
    with Session(engine) as db:
        staff.grant_from_console(db, email=email, role=role)


def start(client: TestClient, email: str = EMAIL, password: str = PASSWORD):  # type: ignore[no-untyped-def]
    return post(client, "/staff/auth/challenges", {"email": email, "password": password})


def emailed_code(outbox: Outbox) -> str:
    found = re.search(r"\b\d{6}\b", outbox.sent[-1].text)
    assert found
    return found.group()


def finish(client: TestClient, challenge: str, code: str):  # type: ignore[no-untyped-def]
    return post(client, "/staff/auth/sessions", {"challenge_id": challenge, "code": code})


def sign_in(client: TestClient, outbox: Outbox, email: str = EMAIL) -> str:
    challenge = start(client, email).json()["challenge_id"]
    return str(finish(client, challenge, emailed_code(outbox)).json()["token"])


def get(client: TestClient, path: str, session: str):  # type: ignore[no-untyped-def]
    return client.get(f"{API_PREFIX}{path}", headers={SESSION_HEADER: session})


def put_roles(client: TestClient, session: str, user_id: str, roles: list[str]):  # type: ignore[no-untyped-def]
    path = f"{API_PREFIX}/staff/users/{user_id}/roles"
    return client.put(path, json={"roles": roles}, headers={SESSION_HEADER: session})


def user_id(client: TestClient, session: str, email: str) -> str:
    items = get(client, "/staff/users", session).json()["items"]
    return str(next(item["id"] for item in items if item["email"] == email))


@pytest.fixture
def admin(client: TestClient, outbox: Outbox, engine: Engine) -> str:
    account(client, outbox, EMAIL)
    grant(engine, EMAIL)
    return sign_in(client, outbox)


def test_staff_sign_in_needs_password_and_code(client: TestClient, admin: str) -> None:
    found = get(client, "/staff/me", admin).json()

    assert found["roles"] == ["admin"]
    assert "manage_users" in found["permissions"]


def test_customer_and_staff_sessions_are_not_interchangeable(
    client: TestClient, admin: str
) -> None:
    customer = log_in(client).json()["token"]

    assert get(client, "/staff/me", customer).status_code == HTTPStatus.UNAUTHORIZED
    assert me(client, admin).status_code == HTTPStatus.UNAUTHORIZED


def test_without_a_role_it_looks_like_a_wrong_password(client: TestClient, outbox: Outbox) -> None:
    account(client, outbox, EMAIL)
    sent = len(outbox.sent)

    response = start(client)

    assert response.json()["code"] == "INVALID_CREDENTIALS"
    assert len(outbox.sent) == sent


def test_a_code_allows_five_attempts(client: TestClient, outbox: Outbox, engine: Engine) -> None:
    account(client, outbox, EMAIL)
    grant(engine, EMAIL)
    challenge = start(client).json()["challenge_id"]
    code = emailed_code(outbox)
    wrong = "000000" if code != "000000" else "111111"

    for _ in range(5):
        assert finish(client, challenge, wrong).json()["code"] == "INVALID_CODE"

    assert finish(client, challenge, code).json()["code"] == "INVALID_CODE"


def test_a_code_expires_and_works_once(
    client: TestClient,
    outbox: Outbox,
    engine: Engine,
    later: Callable[[timedelta], None],
) -> None:
    account(client, outbox, EMAIL)
    grant(engine, EMAIL)
    challenge = start(client).json()["challenge_id"]
    code = emailed_code(outbox)
    assert finish(client, challenge, code).status_code == HTTPStatus.CREATED
    assert finish(client, challenge, code).status_code == HTTPStatus.UNAUTHORIZED

    second = start(client).json()["challenge_id"]
    code = emailed_code(outbox)
    later(timedelta(minutes=11))

    assert finish(client, second, code).status_code == HTTPStatus.UNAUTHORIZED


def test_codes_are_not_stored(client: TestClient, outbox: Outbox, engine: Engine) -> None:
    account(client, outbox, EMAIL)
    grant(engine, EMAIL)
    start(client)
    code = emailed_code(outbox)

    with engine.connect() as connection:
        dump = str(
            connection.execute(
                text(
                    "SELECT (SELECT json_agg(c) FROM staff_challenges c), "
                    "(SELECT json_agg(o.payload) FROM outbox_events o)"
                )
            ).one()
        )

    assert f'"{code}"' not in dump
    assert f"'{code}'" not in dump


def test_an_admin_gives_and_takes_roles(client: TestClient, outbox: Outbox, admin: str) -> None:
    account(client, outbox, OTHER)
    target = user_id(client, admin, OTHER)

    assert put_roles(client, admin, target, ["warehouse"]).status_code == HTTPStatus.NO_CONTENT
    worker = sign_in(client, outbox, OTHER)
    assert get(client, "/staff/me", worker).json()["roles"] == ["warehouse"]
    assert get(client, "/staff/users", worker).json()["code"] == "FORBIDDEN"
    assert get(client, "/staff/audit-entries", worker).json()["code"] == "FORBIDDEN"
    assert put_roles(client, worker, target, ["admin"]).json()["code"] == "FORBIDDEN"

    put_roles(client, admin, target, [])

    assert get(client, "/staff/me", worker).status_code == HTTPStatus.UNAUTHORIZED


def test_an_admin_cannot_drop_their_own_role(client: TestClient, admin: str) -> None:
    response = put_roles(client, admin, user_id(client, admin, EMAIL), [])

    assert response.json()["code"] == "CANNOT_REMOVE_OWN_ADMIN"


def test_role_changes_are_audited(client: TestClient, outbox: Outbox, admin: str) -> None:
    account(client, outbox, OTHER)
    target = user_id(client, admin, OTHER)
    put_roles(client, admin, target, ["finance"])

    entry = get(client, "/staff/audit-entries", admin).json()["items"][0]

    assert entry["action"] == "user.roles_changed"
    assert (entry["before"], entry["after"]) == ({"roles": []}, {"roles": ["finance"]})
    assert entry["actor_id"] == user_id(client, admin, EMAIL)
    assert entry["entity_id"] == target


def test_lists_are_paged(
    client: TestClient, outbox: Outbox, admin: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    account(client, outbox, OTHER)
    monkeypatch.setattr(staff, "PAGE_SIZE", 1)

    first = get(client, "/staff/users", admin).json()
    second = get(client, f"/staff/users?before={first['next_cursor']}", admin).json()

    assert [first["items"][0]["email"], second["items"][0]["email"]] == [OTHER, EMAIL]
    assert second["next_cursor"] is None


def test_a_staff_account_cannot_be_closed(client: TestClient, admin: str) -> None:
    customer = log_in(client).json()["token"]

    response = post(client, "/auth/account-closures", {"password": PASSWORD}, customer)

    assert response.json()["code"] == "STAFF_ACCOUNT_CANNOT_BE_CLOSED"
