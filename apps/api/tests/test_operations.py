"""Logs and the recovery of events that were never handled."""

import json
import logging
import sys
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.logs import JsonFormatter
from app.modules.audit import service as audit
from tests.helpers import Outbox, register


def test_log_lines_are_json_without_exception_messages() -> None:
    try:
        raise ValueError("cannot send to ana@example.com")
    except ValueError:
        record = logging.getLogger("x").makeRecord(
            "x", logging.ERROR, __file__, 1, "Task failed", (), sys.exc_info()
        )

    line = JsonFormatter().format(record)

    entry = json.loads(line)
    assert (entry["severity"], entry["message"], entry["error"]) == (
        "ERROR",
        "Task failed",
        "ValueError",
    )
    assert entry["stack"]
    assert "ana@example.com" not in line


class LostQueue:
    """A process that stopped before running what it had queued."""

    def enqueue(self, event_id: object, run: object) -> None:
        pass


def test_events_that_were_never_handled_can_be_retried(
    client: TestClient, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    monkeypatch.setattr(audit, "get_task_queue", LostQueue)
    register(client)
    assert outbox.sent == []

    assert audit.retry_pending() == (0, 0)  # too recent: the queue may still be on it
    assert audit.retry_pending(older_than=timedelta(0)) == (1, 0)
    assert audit.retry_pending(older_than=timedelta(0)) == (0, 0)

    assert outbox.subjects() == ["Confirmá tu email"]


def test_one_failing_event_does_not_stop_the_rest(
    client: TestClient, outbox: Outbox, monkeypatch: pytest.MonkeyPatch, engine: Engine
) -> None:
    monkeypatch.setattr(audit, "get_task_queue", LostQueue)
    register(client, email="first@example.com")
    register(client, email="second@example.com")
    with engine.begin() as db:
        db.execute(
            text(
                "UPDATE outbox_events SET payload = '{}' "
                "WHERE id = (SELECT id FROM outbox_events ORDER BY id LIMIT 1)"
            )
        )

    assert audit.retry_pending(older_than=timedelta(0)) == (1, 1)
    assert [email.to for email in outbox.sent] == ["second@example.com"]
