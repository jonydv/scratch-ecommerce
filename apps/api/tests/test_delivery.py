"""A paid order until it reaches the door."""

from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.permissions import Role
from tests.helpers import Outbox
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_orders import ReplayTalo, cart_of, checkout, notice, order
from tests.test_orders import empty_carts as empty_carts  # noqa: PLC0414
from tests.test_orders import locality as locality  # noqa: PLC0414
from tests.test_orders import talo as talo  # noqa: PLC0414
from tests.test_orders import variant as variant  # noqa: PLC0414
from tests.test_staff import account, grant, sign_in

PROOF = {"receiver_name": "Ana Pérez", "receiver_document": "30123456"}


@pytest.fixture
def paid(client: TestClient, talo: ReplayTalo, locality: str, variant: str) -> Any:
    placed = checkout(client, cart_of(client, variant), locality)
    notice(client, talo.pay())
    return placed


def step(admin: Staff, placed: Any, name: str, body: object = None) -> Any:
    return admin.call("POST", f"/fulfilment/{placed.json()['order_id']}/{name}", body)


def to_fulfil(admin: Staff) -> list[dict[str, Any]]:
    return list(admin.call("GET", "/fulfilment").json())


def test_an_order_is_prepared_taken_out_and_delivered(
    admin: Staff, client: TestClient, paid: Any, outbox: Outbox
) -> None:
    listed = to_fulfil(admin)

    for name in ("preparation", "dispatch"):
        assert step(admin, paid, name).status_code == HTTPStatus.NO_CONTENT
    assert "en camino" in outbox.sent[-1].subject
    assert step(admin, paid, "delivery", PROOF).status_code == HTTPStatus.NO_CONTENT

    assert [(o["status"], o["zone"]) for o in listed] == [("paid", listed[0]["zone"])]
    assert "total_cents" not in listed[0]
    assert order(client, paid)["status"] == "delivered"
    assert "Entregamos" in outbox.sent[-1].subject
    assert to_fulfil(admin) == []
    seen = admin.call("GET", f"/orders/{paid.json()['order_id']}").json()
    assert [(a["delivered"], a["receiver_document"]) for a in seen["attempts"]] == [
        (True, "30123456")
    ]
    assert not seen["needs_review"]


@pytest.mark.parametrize("name", ["dispatch", "delivery", "failure", "return"])
def test_steps_cannot_be_skipped(admin: Staff, paid: Any, name: str) -> None:
    body = PROOF if name == "delivery" else {"reason": "x"}

    refused = step(admin, paid, name, body)

    assert refused.json()["code"] == "INVALID_STATE_TRANSITION"


def test_there_is_one_retry(admin: Staff, paid: Any, outbox: Outbox) -> None:
    step(admin, paid, "preparation")
    step(admin, paid, "dispatch")
    step(admin, paid, "failure", {"reason": "No había nadie"})
    assert "No pudimos entregar" in outbox.sent[-1].subject
    assert to_fulfil(admin)[0]["can_retry"]

    step(admin, paid, "dispatch")
    step(admin, paid, "failure", {"reason": "Otra vez nadie"})

    assert not to_fulfil(admin)[0]["can_retry"]
    assert step(admin, paid, "dispatch").status_code == HTTPStatus.CONFLICT
    assert step(admin, paid, "return", {"reason": "Volvió"}).status_code == HTTPStatus.NO_CONTENT
    assert to_fulfil(admin) == []


def test_delivery_needs_who_received_it(admin: Staff, paid: Any) -> None:
    step(admin, paid, "preparation")
    step(admin, paid, "dispatch")

    refused = step(admin, paid, "delivery", {"receiver_name": "", "receiver_document": ""})

    assert refused.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_the_document_stays_out_of_the_records(admin: Staff, paid: Any, engine: Engine) -> None:
    step(admin, paid, "preparation")
    step(admin, paid, "dispatch")
    step(admin, paid, "delivery", PROOF)

    with engine.connect() as db:
        for table in ("audit_log", "outbox_events", "order_events"):
            found = db.execute(
                text(f"SELECT count(*) FROM {table} t WHERE t::text LIKE '%30123456%'")  # noqa: S608
            )
            assert found.scalar() == 0


def test_the_warehouse_delivers_without_seeing_payments(
    admin: Staff, client: TestClient, paid: Any, outbox: Outbox, engine: Engine
) -> None:
    email = "deposito@example.com"
    account(client, outbox, email)
    grant(engine, email, Role.WAREHOUSE)
    warehouse = Staff(client, sign_in(client, outbox, email))

    assert warehouse.call("GET", "/fulfilment").status_code == HTTPStatus.OK
    assert warehouse.call("GET", "/orders").status_code == HTTPStatus.FORBIDDEN
    assert step(warehouse, paid, "preparation").status_code == HTTPStatus.NO_CONTENT
