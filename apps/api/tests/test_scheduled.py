"""What Cloud Scheduler calls every hour."""

from collections.abc import Callable
from http import HTTPStatus
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.dependencies import require_task_caller
from tests.helpers import Outbox
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_delivery import paid as paid  # noqa: PLC0414
from tests.test_orders import ReplayTalo, cart_of, checkout, left
from tests.test_orders import empty_carts as empty_carts  # noqa: PLC0414
from tests.test_orders import locality as locality  # noqa: PLC0414
from tests.test_orders import next_day as next_day  # noqa: PLC0414
from tests.test_orders import talo as talo  # noqa: PLC0414
from tests.test_orders import variant as variant  # noqa: PLC0414
from tests.test_returns import act, ask


@pytest.fixture
def scheduler(client: TestClient) -> Callable[[str], Any]:
    """Past the check of who calls, which has its own tests."""
    app = client.app
    assert isinstance(app, FastAPI)
    app.dependency_overrides[require_task_caller] = lambda: None
    return lambda name: client.post(f"/internal/events/{name}")


def test_unpaid_orders_expire_on_their_own(  # noqa: PLR0913, PLR0917
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    next_day: Callable[[], None],
    scheduler: Callable[[str], Any],
    outbox: Outbox,
) -> None:
    checkout(client, cart_of(client, variant), locality)
    next_day()

    assert scheduler("order-expirations").status_code == HTTPStatus.NO_CONTENT

    assert left(client)
    assert "venció" in outbox.sent[-1].subject


def test_a_pending_refund_is_followed_without_anyone_looking(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    paid: Any,
    talo: ReplayTalo,
    outbox: Outbox,
    scheduler: Callable[[str], Any],
) -> None:
    talo.refund_status = "PENDING"
    ask(client, paid)
    act(admin, admin, "talo-refund")
    talo.refund_status = "SUCCESS"

    assert scheduler("pending-refunds").status_code == HTTPStatus.NO_CONTENT

    assert "devolvimos" in outbox.sent[-1].subject
