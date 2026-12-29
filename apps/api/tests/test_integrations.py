import time
from hashlib import sha1
from typing import Any

import httpx2
import pytest

from app.core import tasks
from app.core.settings import get_settings
from app.integrations.breached_passwords import PwnedPasswordsChecker
from app.integrations.email import (
    Email,
    ResendEmailSender,
    SmtpEmailSender,
    get_email_sender,
)

PASSWORD = "correct horse battery"
SUFFIX = sha1(PASSWORD.encode(), usedforsecurity=False).hexdigest().upper()[5:]


def answer_with(monkeypatch: pytest.MonkeyPatch, body: str) -> list[str]:
    requested: list[str] = []

    def get(url: str, **_: object) -> httpx2.Response:
        requested.append(url)
        return httpx2.Response(200, text=body, request=httpx2.Request("GET", url))

    monkeypatch.setattr(httpx2, "get", get)
    return requested


@pytest.mark.parametrize(("count", "expected"), [(12, True), (0, False)])
def test_leaked_passwords_are_detected(
    monkeypatch: pytest.MonkeyPatch, count: int, expected: bool
) -> None:
    requested = answer_with(monkeypatch, f"ABC:3\n{SUFFIX}:{count}")

    assert PwnedPasswordsChecker().is_breached(PASSWORD) is expected
    assert SUFFIX not in requested[0]  # only the prefix leaves the server


def test_an_outage_does_not_block_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    def get(url: str, **_: object) -> httpx2.Response:
        raise httpx2.ConnectError("down")

    monkeypatch.setattr(httpx2, "get", get)

    assert PwnedPasswordsChecker().is_breached(PASSWORD) is False


def test_a_failing_task_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "sleep", lambda _: None)
    calls: list[int] = []

    def flaky() -> None:
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("provider down")

    tasks.LocalTaskQueue()._run(flaky)

    assert len(calls) == 3


MESSAGE = Email("ana@example.com", "Asunto", "texto", "<p>texto</p>", "event/template")


def test_resend_gets_the_email_with_its_idempotency_key(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, Any]] = []

    def post(url: str, **options: Any) -> httpx2.Response:
        calls.append({"url": url, **options})
        return httpx2.Response(200, json={"id": "1"}, request=httpx2.Request("POST", url))

    monkeypatch.setattr(httpx2, "post", post)

    ResendEmailSender("key").send(MESSAGE)

    assert calls[0]["url"] == "https://api.resend.com/emails"
    assert calls[0]["headers"] == {
        "Authorization": "Bearer key",
        "Idempotency-Key": "event/template",
    }
    assert calls[0]["json"]["to"] == ["ana@example.com"]


def test_a_refusal_from_resend_raises_so_it_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    def post(url: str, **_: object) -> httpx2.Response:
        return httpx2.Response(403, request=httpx2.Request("POST", url))

    monkeypatch.setattr(httpx2, "post", post)

    with pytest.raises(httpx2.HTTPStatusError):
        ResendEmailSender("key").send(MESSAGE)


@pytest.mark.parametrize(("key", "expected"), [("", SmtpEmailSender), ("re_x", ResendEmailSender)])
def test_the_key_decides_who_sends(
    monkeypatch: pytest.MonkeyPatch, key: str, expected: type
) -> None:
    monkeypatch.setenv("RESEND_API_KEY", key)
    get_settings.cache_clear()
    get_email_sender.cache_clear()

    assert isinstance(get_email_sender(), expected)

    get_email_sender.cache_clear()
