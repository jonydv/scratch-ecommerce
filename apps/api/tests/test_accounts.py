"""Account flows against a real PostgreSQL, with the schema built by the migrations."""

import re
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, func, select, text
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session
from testcontainers.postgres import PostgresContainer

from app.core import database, tasks
from app.core.database import sqlalchemy_url
from app.integrations.breached_passwords import get_breached_password_checker
from app.integrations.email import Email
from app.main import API_PREFIX, create_app
from app.modules.audit import service as audit
from app.modules.audit.models import AuditLog
from app.modules.auth import passwords
from app.modules.auth.models import User
from app.modules.auth.router import SESSION_HEADER
from app.modules.notifications import service as notifications
from tests.conftest import TEST_TOKEN

API_DIR = Path(__file__).parents[1]
EMAIL = "ana@example.com"
PASSWORD = "correct horse battery"
NEW_PASSWORD = "another long password"
BREACHED = "password-from-a-leak"


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer("postgres:18-alpine", driver=None) as container:
        url = container.get_connection_url()
        config = Config(str(API_DIR / "alembic.ini"))
        config.attributes["database_url"] = url
        command.upgrade(config, "head")
        command.check(config)  # the models and the migrations say the same
        yield url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(sqlalchemy_url(database_url))
    yield engine
    engine.dispose()


class Outbox:
    def __init__(self) -> None:
        self.sent: list[Email] = []

    def send(self, email: Email) -> None:
        self.sent.append(email)

    def token(self) -> str:
        link = re.search(r"https?://\S+", self.sent[-1].text)
        assert link
        return parse_qs(urlparse(link.group()).query)["token"][0]

    def subjects(self) -> list[str]:
        return [email.subject for email in self.sent]


class InlineQueue:
    def enqueue(self, task: tasks.Task) -> None:
        task()


class FakeChecker:
    def is_breached(self, password: str) -> bool:
        return password == BREACHED


@pytest.fixture
def outbox() -> Outbox:
    return Outbox()


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch, database_url: str, engine: Engine, outbox: Outbox
) -> Iterator[TestClient]:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE audit_log DISABLE TRIGGER audit_log_append_only"))
        connection.execute(
            text(
                "TRUNCATE users, customers, sessions, auth_tokens, auth_throttles, "
                "email_messages, audit_log, outbox_events"
            )
        )
        connection.execute(text("ALTER TABLE audit_log ENABLE TRIGGER audit_log_append_only"))
    monkeypatch.setenv("DATABASE_URL", database_url)
    database.get_engine.cache_clear()
    database.get_session_factory.cache_clear()
    monkeypatch.setattr(audit, "get_task_queue", InlineQueue)
    monkeypatch.setattr(notifications, "get_email_sender", lambda: outbox)
    monkeypatch.setattr(passwords, "get_breached_password_checker", FakeChecker)
    get_breached_password_checker.cache_clear()
    with TestClient(create_app(), headers={"Authorization": f"Bearer {TEST_TOKEN}"}) as client:
        yield client
    database.get_engine().dispose()
    database.get_engine.cache_clear()
    database.get_session_factory.cache_clear()


@pytest.fixture
def later(monkeypatch: pytest.MonkeyPatch) -> Callable[[timedelta], None]:
    """Moves the clock of the application forward."""

    def move(delta: timedelta) -> None:
        moment = datetime.now(UTC) + delta
        for module in (
            "app.modules.auth.service",
            "app.modules.auth.throttle",
            "app.modules.auth.repository",
        ):
            monkeypatch.setattr(f"{module}.utc_now", lambda: moment)

    return move


def post(client: TestClient, path: str, body: dict[str, str], session: str = ""):  # type: ignore[no-untyped-def]
    headers = {SESSION_HEADER: session} if session else {}
    return client.post(f"{API_PREFIX}{path}", json=body, headers=headers)


def register(client: TestClient, password: str = PASSWORD, email: str = EMAIL):  # type: ignore[no-untyped-def]
    body = {"full_name": "Ana", "email": email, "password": password}
    return post(client, "/auth/registrations", body)


def log_in(client: TestClient, password: str = PASSWORD, email: str = EMAIL):  # type: ignore[no-untyped-def]
    return post(client, "/auth/sessions", {"email": email, "password": password})


def me(client: TestClient, session: str):  # type: ignore[no-untyped-def]
    return client.get(f"{API_PREFIX}/users/me", headers={SESSION_HEADER: session})


def verified_session(client: TestClient, outbox: Outbox) -> str:
    register(client)
    post(client, "/auth/email-verifications", {"token": outbox.token()})
    return str(log_in(client).json()["token"])


def test_register_verify_and_log_in(client: TestClient, outbox: Outbox) -> None:
    assert register(client, email="ANA@Example.com").status_code == HTTPStatus.ACCEPTED
    assert log_in(client).json()["code"] == "EMAIL_NOT_VERIFIED"

    verified = post(client, "/auth/email-verifications", {"token": outbox.token()})
    session = log_in(client).json()["token"]

    assert verified.status_code == HTTPStatus.NO_CONTENT
    assert me(client, session).json() == {"email": EMAIL, "full_name": "Ana"}
    assert outbox.subjects() == ["Confirmá tu email", "Tu cuenta está lista"]


def test_passwords_and_tokens_are_not_stored_in_clear(
    client: TestClient, outbox: Outbox, engine: Engine
) -> None:
    register(client)
    link_token = outbox.token()
    post(client, "/auth/email-verifications", {"token": link_token})
    session = log_in(client).json()["token"]
    with engine.connect() as connection:
        dump = str(
            connection.execute(
                text(
                    "SELECT (SELECT json_agg(u) FROM users u), "
                    "(SELECT json_agg(s) FROM sessions s), "
                    "(SELECT json_agg(o) FROM outbox_events o), "
                    "(SELECT json_agg(a) FROM audit_log a)"
                )
            ).one()
        )
    assert PASSWORD not in dump
    assert session not in dump
    assert link_token not in dump


@pytest.mark.parametrize(
    ("password", "code"),
    [
        ("short", "PASSWORD_TOO_SHORT"),
        ("x" * 129, "PASSWORD_TOO_LONG"),
        (BREACHED, "PASSWORD_BREACHED"),
    ],
)
def test_weak_passwords_are_rejected(client: TestClient, password: str, code: str) -> None:
    assert register(client, password).json()["code"] == code


def test_a_link_works_once(client: TestClient, outbox: Outbox) -> None:
    register(client)
    token = outbox.token()
    post(client, "/auth/email-verifications", {"token": token})

    again = post(client, "/auth/email-verifications", {"token": token})

    assert again.json()["code"] == "INVALID_OR_EXPIRED_LINK"


def test_an_expired_or_forged_link_is_rejected(
    client: TestClient,
    outbox: Outbox,
    later: Callable[[timedelta], None],
) -> None:
    register(client)
    token = outbox.token()
    forged = token[:-1] + ("0" if token[-1] != "0" else "1")
    assert post(client, "/auth/email-verifications", {"token": forged}).status_code == 400

    later(timedelta(hours=25))

    assert post(client, "/auth/email-verifications", {"token": token}).status_code == 400


def test_registering_an_existing_email_looks_the_same(client: TestClient, outbox: Outbox) -> None:
    verified_session(client, outbox)

    response = register(client, NEW_PASSWORD)

    assert response.status_code == HTTPStatus.ACCEPTED
    assert outbox.subjects()[-1] == "Ya tenés una cuenta"
    assert log_in(client).status_code == HTTPStatus.CREATED  # the password did not change


def test_unknown_and_wrong_password_look_the_same(client: TestClient, outbox: Outbox) -> None:
    verified_session(client, outbox)

    wrong = log_in(client, NEW_PASSWORD)
    unknown = log_in(client, email="nobody@example.com")

    assert (wrong.status_code, wrong.json()["code"]) == (401, "INVALID_CREDENTIALS")
    assert (unknown.status_code, unknown.json()["code"]) == (401, "INVALID_CREDENTIALS")


@pytest.mark.parametrize("email", [EMAIL, "nobody@example.com"])
def test_repeated_failures_force_a_growing_wait(
    client: TestClient,
    outbox: Outbox,
    email: str,
    later: Callable[[timedelta], None],
) -> None:
    verified_session(client, outbox)
    for _ in range(5):
        log_in(client, NEW_PASSWORD, email)

    assert log_in(client, email=email).status_code == HTTPStatus.TOO_MANY_REQUESTS

    later(timedelta(seconds=31))
    assert log_in(client, NEW_PASSWORD, email).status_code == HTTPStatus.UNAUTHORIZED
    later(timedelta(seconds=62))
    assert log_in(client, NEW_PASSWORD, email).status_code == HTTPStatus.TOO_MANY_REQUESTS


def test_parallel_guesses_cannot_skip_the_limit(client: TestClient, outbox: Outbox) -> None:
    verified_session(client, outbox)

    with ThreadPoolExecutor(max_workers=12) as pool:
        statuses = list(pool.map(lambda _: log_in(client, NEW_PASSWORD).status_code, range(12)))

    assert statuses.count(HTTPStatus.UNAUTHORIZED) == 5
    assert statuses.count(HTTPStatus.TOO_MANY_REQUESTS) == 7


def test_recovery_answers_the_same_for_any_email(client: TestClient, outbox: Outbox) -> None:
    verified_session(client, outbox)
    sent = len(outbox.sent)

    known = post(client, "/auth/password-reset-requests", {"email": EMAIL})
    unknown = post(client, "/auth/password-reset-requests", {"email": "nobody@example.com"})

    assert (known.status_code, known.content) == (unknown.status_code, unknown.content)
    assert len(outbox.sent) == sent + 1


def test_reset_changes_the_password_and_closes_other_sessions(
    client: TestClient, outbox: Outbox
) -> None:
    old_session = verified_session(client, outbox)
    post(client, "/auth/password-reset-requests", {"email": EMAIL})
    token = outbox.token()

    rejected = post(client, "/auth/password-resets", {"token": token, "password": "short"})
    reset = post(client, "/auth/password-resets", {"token": token, "password": NEW_PASSWORD})

    assert rejected.json()["code"] == "PASSWORD_TOO_SHORT"  # and the link survived
    assert reset.status_code == HTTPStatus.CREATED
    assert me(client, reset.json()["token"]).status_code == HTTPStatus.OK
    assert me(client, old_session).json()["code"] == "SESSION_EXPIRED"
    assert log_in(client, NEW_PASSWORD).status_code == HTTPStatus.CREATED
    assert outbox.subjects()[-1] == "Cambiaste tu contraseña"


def test_change_password_keeps_only_this_session(client: TestClient, outbox: Outbox) -> None:
    session = verified_session(client, outbox)
    other = log_in(client).json()["token"]
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}

    wrong = post(client, "/auth/password-changes", {**body, "current_password": "no"}, session)
    changed = post(client, "/auth/password-changes", body, session)

    assert wrong.json()["code"] == "INVALID_CREDENTIALS"
    assert changed.status_code == HTTPStatus.NO_CONTENT
    assert me(client, session).status_code == HTTPStatus.OK
    assert me(client, other).status_code == HTTPStatus.UNAUTHORIZED


def test_log_out_and_session_expiry(
    client: TestClient,
    outbox: Outbox,
    later: Callable[[timedelta], None],
) -> None:
    session = verified_session(client, outbox)
    other = log_in(client).json()["token"]

    client.delete(f"{API_PREFIX}/auth/sessions/current", headers={SESSION_HEADER: session})
    assert me(client, session).status_code == HTTPStatus.UNAUTHORIZED
    assert me(client, other).status_code == HTTPStatus.OK

    later(timedelta(days=31))
    assert me(client, other).status_code == HTTPStatus.UNAUTHORIZED


def test_one_address_cannot_be_flooded(client: TestClient, outbox: Outbox) -> None:
    for _ in range(6):
        register(client)

    assert len(outbox.sent) == 3


def test_an_event_processed_twice_sends_one_email(
    client: TestClient, outbox: Outbox, engine: Engine
) -> None:
    register(client)
    with Session(engine) as db:
        event_id = db.execute(text("SELECT id FROM outbox_events")).scalar_one()
        db.execute(text("UPDATE outbox_events SET processed_at = NULL"))
        db.commit()

    audit.process(event_id)

    assert len(outbox.sent) == 1


def test_a_failed_change_leaves_nothing_behind(client: TestClient, engine: Engine) -> None:
    register(client, "short")

    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
        assert db.scalar(select(func.count()).select_from(AuditLog)) == 0


def test_the_audit_log_cannot_be_rewritten(client: TestClient, engine: Engine) -> None:
    register(client)

    for statement in ("UPDATE audit_log SET action = 'x'", "DELETE FROM audit_log"):
        with pytest.raises(DatabaseError, match="only accepts new rows"), engine.begin() as db:
            db.execute(text(statement))
