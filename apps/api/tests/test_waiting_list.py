"""The waiting list of the home page."""

from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.permissions import Role
from app.dependencies import SESSION_HEADER
from app.main import API_PREFIX
from tests.helpers import EMAIL, Outbox
from tests.test_staff import account, grant, sign_in

URL = f"{API_PREFIX}/waiting-list"
STAFF_URL = f"{API_PREFIX}/staff/waiting-list"


@pytest.fixture(autouse=True)
def empty_list(client: TestClient, engine: Engine) -> None:
    with engine.begin() as db:
        db.execute(text("TRUNCATE waiting_list"))


def staff(client: TestClient, outbox: Outbox, engine: Engine, role: Role) -> dict[str, str]:
    account(client, outbox, EMAIL)
    grant(engine, EMAIL, role)
    return {SESSION_HEADER: sign_in(client, outbox)}


def test_an_address_is_kept_once(client: TestClient, outbox: Outbox, engine: Engine) -> None:
    for email in ("Lucia@Example.com", "lucia@example.com"):
        response = client.post(URL, json={"email": email, "consent": True})
        assert response.status_code == HTTPStatus.ACCEPTED
    admin = staff(client, outbox, engine, Role.ADMIN)

    page = client.get(STAFF_URL, headers=admin).json()

    assert page["total"] == 1
    assert [entry["email"] for entry in page["items"]] == ["lucia@example.com"]


@pytest.mark.parametrize(
    "body",
    [
        {"email": "lucia@example.com", "consent": False},
        {"email": "lucia@example.com"},
        {"email": "lucia", "consent": True},
    ],
)
def test_nothing_is_kept_without_consent_and_a_real_address(
    client: TestClient, engine: Engine, body: dict[str, object]
) -> None:
    assert client.post(URL, json=body).status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    with engine.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM waiting_list")) == 0


def test_an_address_can_be_deleted_and_stays_out_of_the_audit_log(
    client: TestClient, outbox: Outbox, engine: Engine
) -> None:
    client.post(URL, json={"email": "lucia@example.com", "consent": True})
    admin = staff(client, outbox, engine, Role.ADMIN)
    [entry] = client.get(STAFF_URL, headers=admin).json()["items"]

    response = client.delete(f"{STAFF_URL}/{entry['id']}", headers=admin)

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert client.get(STAFF_URL, headers=admin).json()["total"] == 0
    with engine.connect() as db:
        query = "SELECT * FROM audit_log WHERE action = 'waiting_list.removed'"
        [record] = db.execute(text(query)).all()
        assert "lucia" not in str(record)


def test_only_administrators_see_the_addresses(
    client: TestClient, outbox: Outbox, engine: Engine
) -> None:
    manager = staff(client, outbox, engine, Role.STORE_MANAGER)

    assert client.get(STAFF_URL, headers=manager).status_code == HTTPStatus.FORBIDDEN
