"""The Cloud Tasks queue and who may call the endpoints it uses."""

from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from types import SimpleNamespace
from typing import Any
from uuid import uuid7

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.settings import Settings, get_settings
from app.integrations import cloud_tasks
from app.modules.audit import service as audit
from tests.helpers import Outbox, register

API_URL = "https://api.example.run.app"
CALLER = "tasks@example.iam.gserviceaccount.com"
QUEUE = "projects/p/locations/l/queues/q"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeTasksClient:
    def __init__(self) -> None:
        self.created: list[Any] = []

    def create_task(self, *, parent: str, task: Any) -> None:
        self.created.append((parent, task))


def test_a_task_calls_the_api_back_with_an_identity_and_no_secret() -> None:
    client = FakeTasksClient()
    event_id = uuid7()

    cloud_tasks.CloudTasksQueue(client, QUEUE, API_URL, CALLER).enqueue(event_id, None)

    parent, task = client.created[0]
    assert parent == QUEUE
    assert task.http_request.url == f"{API_URL}/internal/events/{event_id}"
    assert task.http_request.oidc_token.service_account_email == CALLER
    assert not task.http_request.headers


@pytest.fixture
def configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TASKS_CALLER_EMAIL", CALLER)
    monkeypatch.setenv("API_PUBLIC_URL", API_URL)
    get_settings.cache_clear()
    keys = SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key=KEY.public_key()))
    monkeypatch.setattr(cloud_tasks, "get_google_keys", lambda: keys)


def token(**changes: object) -> str:
    now = datetime.now(UTC)
    claims = {
        "iss": "https://accounts.google.com",
        "aud": API_URL,
        "email": CALLER,
        "email_verified": True,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        **changes,
    }
    return jwt.encode(claims, KEY, algorithm="RS256")


def call(client: TestClient, path: str, bearer: str):  # type: ignore[no-untyped-def]
    return client.post(path, headers={"Authorization": f"Bearer {bearer}"})


class LostQueue:
    def enqueue(self, event_id: object, run: object) -> None:
        pass


@pytest.mark.usefixtures("configured")
def test_google_can_run_an_event(
    client: TestClient,
    outbox: Outbox,
    monkeypatch: pytest.MonkeyPatch,
    engine: Any,
) -> None:
    ids: list[object] = []
    monkeypatch.setattr(
        audit, "get_task_queue", lambda: SimpleNamespace(enqueue=lambda i, _: ids.append(i))
    )
    register(client)

    response = call(client, f"/internal/events/{ids[0]}", token())

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert outbox.subjects() == ["Confirmá tu email"]
    assert call(client, "/internal/events/retry", token()).status_code == HTTPStatus.NO_CONTENT


@pytest.mark.usefixtures("configured")
@pytest.mark.parametrize(
    "bearer",
    [
        token(email="someone@else.example"),
        token(aud="https://other.run.app"),
        token(iss="https://evil.example"),
        "",
    ],
    ids=["account", "audience", "issuer", "missing"],
)
def test_nobody_else_can_run_events(client: TestClient, bearer: str) -> None:
    response = call(client, "/internal/events/retry", bearer)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_without_configuration_the_endpoints_reject_everyone(client: TestClient) -> None:
    response = call(client, "/internal/events/retry", token())

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_a_queue_that_cannot_be_reached_does_not_fail_the_request(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def enqueue(event_id: object, run: object) -> None:
        raise RuntimeError("queue down")

    monkeypatch.setattr(audit, "get_task_queue", lambda: SimpleNamespace(enqueue=enqueue))

    assert register(client).status_code == HTTPStatus.ACCEPTED


def test_outside_local_emails_need_a_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging")

    with pytest.raises(ValidationError, match="RESEND_API_KEY"):
        Settings()
