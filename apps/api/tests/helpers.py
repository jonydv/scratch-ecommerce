"""Fakes and request shortcuts shared by the tests that use the database."""

import re
from urllib.parse import parse_qs, urlparse
from uuid import UUID

from fastapi.testclient import TestClient

from app.core import tasks
from app.dependencies import SESSION_HEADER
from app.integrations.email import Email
from app.main import API_PREFIX

EMAIL = "ana@example.com"
PASSWORD = "correct horse battery"
NEW_PASSWORD = "another long password"
BREACHED = "password-from-a-leak"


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
    def enqueue(self, event_id: UUID, run: tasks.Task) -> None:
        run()


class FakeChecker:
    def is_breached(self, password: str) -> bool:
        return password == BREACHED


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
