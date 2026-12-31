"""A paid order until it reaches the door."""

from datetime import date, timedelta
from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.permissions import Role
from app.core.settings import get_settings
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
    return admin.call("POST", f"/orders/{placed.json()['order_id']}/{name}", body)


def route(admin: Staff) -> list[dict[str, Any]]:
    return list(admin.call("GET", "/route").json())


def listed(admin: Staff, query: str = "") -> dict[str, Any]:
    return dict(admin.call("GET", f"/orders{query}").json())


def test_an_order_is_prepared_taken_out_and_delivered(
    admin: Staff, client: TestClient, paid: Any, outbox: Outbox
) -> None:
    assert route(admin) == []
    assert listed(admin)["counts"]["to_prepare"] == 1

    assert step(admin, paid, "preparation").status_code == HTTPStatus.NO_CONTENT
    ready = route(admin)
    assert step(admin, paid, "dispatch").status_code == HTTPStatus.NO_CONTENT
    assert "en camino" in outbox.sent[-1].subject
    assert step(admin, paid, "delivery", PROOF).status_code == HTTPStatus.NO_CONTENT

    assert [o["status"] for o in ready] == ["preparing"]
    assert "total_cents" not in ready[0]
    assert order(client, paid)["status"] == "delivered"
    assert "Entregamos" in outbox.sent[-1].subject
    assert route(admin) == []
    seen = admin.call("GET", f"/orders/{paid.json()['order_id']}").json()
    assert [(a["delivered"], a["receiver_document"]) for a in seen["attempts"]] == [
        (True, "30123456")
    ]
    assert not seen["needs_review"]


def test_the_table_filters_and_searches(admin: Staff, paid: Any) -> None:
    number = listed(admin)["items"][0]["number"]

    def found(query: str) -> int:
        return len(listed(admin, query)["items"])

    assert found("?view=to_prepare") == 1
    assert found("?view=ready") == 0
    assert found(f"?q={number.lower()}") == 1
    assert found("?q=perez") == 1
    assert found("?q=nadie") == 0


def test_what_is_ready_leaves_at_once(admin: Staff, paid: Any, outbox: Outbox) -> None:
    order_id = paid.json()["order_id"]
    step(admin, paid, "preparation")

    for _ in range(2):  # twice does not send it twice
        answer = admin.call("POST", "/route/departure", {"order_ids": [order_id]})
        assert answer.status_code == HTTPStatus.NO_CONTENT

    assert route(admin)[0]["status"] == "in_transit"
    assert sum("en camino" in subject for subject in outbox.subjects()) == 1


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
    assert route(admin)[0]["can_retry"]

    step(admin, paid, "dispatch")
    step(admin, paid, "failure", {"reason": "Otra vez nadie"})

    assert not route(admin)[0]["can_retry"]
    assert step(admin, paid, "dispatch").status_code == HTTPStatus.CONFLICT
    assert step(admin, paid, "return", {"reason": "Volvió"}).status_code == HTTPStatus.NO_CONTENT
    assert route(admin) == []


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


def test_the_warehouse_works_without_seeing_money(
    admin: Staff, client: TestClient, paid: Any, outbox: Outbox, engine: Engine
) -> None:
    email = "deposito@example.com"
    account(client, outbox, email)
    grant(engine, email, Role.WAREHOUSE)
    warehouse = Staff(client, sign_in(client, outbox, email))

    seen = warehouse.call("GET", f"/orders/{paid.json()['order_id']}").json()
    rows = warehouse.call("GET", "/orders").json()["items"]

    assert (seen["total_cents"], seen["payment"], seen["items"][0]["total_cents"]) == (
        None,
        None,
        None,
    )
    assert rows[0]["total_cents"] is None
    assert step(warehouse, paid, "preparation").status_code == HTTPStatus.NO_CONTENT
    assert warehouse.call("GET", "/route").status_code == HTTPStatus.OK


def test_the_store_hears_about_a_payment(  # noqa: PLR0913, PLR0917
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    outbox: Outbox,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STORE_NOTIFICATIONS_EMAIL", "tienda@example.com")
    get_settings.cache_clear()
    checkout(client, cart_of(client, variant), locality)

    notice(client, talo.pay())

    told = [email for email in outbox.sent if email.to == "tienda@example.com"]
    assert [email.subject.endswith("pagado") for email in told] == [True]


def test_a_suspended_run_moves_its_orders_and_tells(
    admin: Staff, client: TestClient, paid: Any, outbox: Outbox
) -> None:
    day = order(client, paid)["delivery_date"]
    body = {"day": day, "note": "Camino cortado"}

    answer = admin.call("POST", "/route/suspension", body)

    assert answer.status_code == HTTPStatus.NO_CONTENT
    moved = order(client, paid)["delivery_date"]
    assert moved > day
    assert "nueva fecha" in outbox.sent[-1].subject
    closures = admin.call("GET", "/delivery-closures").json()
    assert [c["day"] for c in closures] == [day]
    admin.call("DELETE", f"/delivery-closures/{closures[0]['id']}")


def test_a_suspended_run_can_be_moved_to_a_chosen_day(
    admin: Staff, client: TestClient, paid: Any
) -> None:
    day = order(client, paid)["delivery_date"]
    chosen = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    body = {"day": day, "new_day": chosen, "note": "Lluvia"}

    answer = admin.call("POST", "/route/suspension", body)

    assert answer.status_code == HTTPStatus.NO_CONTENT
    assert order(client, paid)["delivery_date"] == chosen
    closure = admin.call("GET", "/delivery-closures").json()[0]
    admin.call("DELETE", f"/delivery-closures/{closure['id']}")


def test_orders_cannot_be_moved_to_the_suspended_day(
    admin: Staff, client: TestClient, paid: Any
) -> None:
    day = order(client, paid)["delivery_date"]
    body = {"day": day, "new_day": day, "note": "x"}

    answer = admin.call("POST", "/route/suspension", body)

    assert answer.status_code == HTTPStatus.CONFLICT
    assert admin.call("GET", "/delivery-closures").json() == []


def test_a_day_that_is_over_cannot_be_suspended(admin: Staff) -> None:
    body = {"day": "2000-01-01", "note": "x"}

    assert admin.call("POST", "/route/suspension", body).status_code == HTTPStatus.CONFLICT
