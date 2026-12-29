import time
from hashlib import sha1

import httpx2
import pytest

from app.core import tasks
from app.integrations.breached_passwords import PwnedPasswordsChecker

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
