"""Account flows against a real PostgreSQL, with the schema built by the migrations."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select, text
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session

from app.dependencies import SESSION_HEADER
from app.main import API_PREFIX
from app.modules.audit import service as audit
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User
from tests.helpers import (
    BREACHED,
    EMAIL,
    NEW_PASSWORD,
    PASSWORD,
    Outbox,
    log_in,
    me,
    post,
    register,
    verified_session,
)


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


def ask_new_email(client: TestClient, session: str, email: str, password: str = PASSWORD):  # type: ignore[no-untyped-def]
    body = {"new_email": email, "password": password}
    return post(client, "/auth/email-change-requests", body, session)


def test_changing_the_email_is_confirmed_from_the_new_address(
    client: TestClient, outbox: Outbox
) -> None:
    session = verified_session(client, outbox)
    assert ask_new_email(client, session, "new@example.com", "no").status_code == 401

    assert ask_new_email(client, session, "new@example.com").status_code == HTTPStatus.ACCEPTED
    notice, confirmation = outbox.sent[-2:]
    assert (notice.to, confirmation.to) == (EMAIL, "new@example.com")

    changed = post(client, "/auth/email-changes", {"token": outbox.token()})

    assert changed.status_code == HTTPStatus.NO_CONTENT
    assert me(client, session).status_code == HTTPStatus.UNAUTHORIZED
    assert log_in(client).status_code == HTTPStatus.UNAUTHORIZED
    assert log_in(client, email="new@example.com").status_code == HTTPStatus.CREATED


def test_an_address_in_use_is_not_disclosed_or_taken(client: TestClient, outbox: Outbox) -> None:
    register(client, email="taken@example.com")
    session = verified_session(client, outbox)

    response = ask_new_email(client, session, "taken@example.com")

    assert response.status_code == HTTPStatus.ACCEPTED
    assert outbox.subjects()[-1] == "Ya tenés una cuenta"


def test_a_new_password_cancels_a_pending_email_change(client: TestClient, outbox: Outbox) -> None:
    session = verified_session(client, outbox)
    ask_new_email(client, session, "thief@example.com")
    token = outbox.token()
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    post(client, "/auth/password-changes", body, session)

    assert post(client, "/auth/email-changes", {"token": token}).status_code == 400


def test_closing_the_account_deletes_the_personal_data(
    client: TestClient, outbox: Outbox, engine: Engine
) -> None:
    session = verified_session(client, outbox)
    closure = "/auth/account-closures"
    assert post(client, closure, {"password": "no"}, session).status_code == 401

    assert post(client, closure, {"password": PASSWORD}, session).status_code == 204

    with engine.connect() as connection:
        dump = str(
            connection.execute(
                text(
                    "SELECT (SELECT json_agg(u) FROM users u), "
                    "(SELECT json_agg(c) FROM customers c), "
                    "(SELECT json_agg(s) FROM sessions s), "
                    "(SELECT json_agg(a) FROM audit_log a), "
                    "(SELECT json_agg(o) FROM outbox_events o)"
                )
            ).one()
        )
    assert EMAIL not in dump
    assert "Ana" not in dump
    assert me(client, session).status_code == HTTPStatus.UNAUTHORIZED
    assert register(client).status_code == HTTPStatus.ACCEPTED  # the address is free again
