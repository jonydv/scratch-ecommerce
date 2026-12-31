"""Changing a delivered article for another size."""

from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.core.permissions import Role
from tests.helpers import Outbox
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_delivery import PROOF, step
from tests.test_orders import ReplayTalo, cart_of, checkout, notice, order
from tests.test_orders import empty_carts as empty_carts  # noqa: PLC0414
from tests.test_orders import locality as locality  # noqa: PLC0414
from tests.test_orders import talo as talo  # noqa: PLC0414
from tests.test_returns import ask, movements, of_order
from tests.test_staff import account, grant, sign_in

SMALL, MEDIUM, LARGE = 0, 1, 2
STOCK = 3


@pytest.fixture
def shirt(admin: Staff) -> dict[str, Any]:
    """Three sizes; the large one costs more."""
    product = admin.product(
        name="Remera",
        category_id=admin.category("Ropa"),
        description="Algodón.",
        options=[{"name": "Talle", "values": ["S", "M", "L"]}],
    )
    for index, price in ((SMALL, 150_000), (MEDIUM, 150_000), (LARGE, 180_000)):
        admin.variant(product, index, price_cents=price)
        admin.stock(product, STOCK, index)
    admin.status(product, "published")
    return dict(admin.read(product["id"]))


@pytest.fixture
def delivered(
    admin: Staff, client: TestClient, talo: ReplayTalo, locality: str, shirt: dict[str, Any]
) -> Any:
    token = cart_of(client, shirt["variants"][SMALL]["id"])
    placed = checkout(client, token, locality)
    notice(client, talo.pay())
    step(admin, placed, "preparation")
    step(admin, placed, "dispatch")
    step(admin, placed, "delivery", PROOF)
    return placed


def view(admin: Staff, placed: Any) -> dict[str, Any]:
    return dict(admin.call("GET", f"/orders/{placed.json()['order_id']}/exchange").json())


def start(admin: Staff, placed: Any, variant_id: str) -> Any:
    body = {"item_id": view(admin, placed)["lines"][0]["item_id"], "variant_id": variant_id}
    return admin.call("POST", f"/orders/{placed.json()['order_id']}/exchange", body)


def act(staff: Staff, admin: Staff, placed: Any, name: str, body: object = None) -> Any:
    exchange = view(admin, placed)["exchange"]["id"]
    return staff.call("POST", f"/exchanges/{exchange}/{name}", body)


def stock(admin: Staff, shirt: dict[str, Any]) -> list[int]:
    return [v["stock"] for v in admin.read(shirt["id"])["variants"]]


def test_only_the_same_price_is_offered(admin: Staff, delivered: Any) -> None:
    choices = view(admin, delivered)["lines"][0]["choices"]

    assert [c["option_values"] for c in choices] == [{"Talle": "M"}]


def test_a_size_is_changed_in_one_visit(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    delivered: Any,
    shirt: dict[str, Any],
    outbox: Outbox,
    engine: Engine,
) -> None:
    medium = shirt["variants"][MEDIUM]["id"]
    assert start(admin, delivered, medium).status_code == HTTPStatus.NO_CONTENT
    assert "cambio" in outbox.sent[-1].subject.lower()
    assert view(admin, delivered)["lines"] == []  # one at a time

    assert act(admin, admin, delivered, "handover").status_code == HTTPStatus.NO_CONTENT
    assert order(client, delivered)["items"][0]["option_values"] == {"Talle": "M"}
    assert stock(admin, shirt) == [2, 2, STOCK]

    body = {"damaged": False}
    assert act(admin, admin, delivered, "inspection", body).status_code == HTTPStatus.NO_CONTENT
    assert stock(admin, shirt) == [STOCK, 2, STOCK]
    assert movements(engine)[:2] == [("return", 1), ("exchange", -1)]
    assert of_order(client, delivered)["exchange"]["status"] == "exchanged"


def test_a_damaged_article_stays_out_of_stock(
    admin: Staff, delivered: Any, shirt: dict[str, Any]
) -> None:
    start(admin, delivered, shirt["variants"][MEDIUM]["id"])
    act(admin, admin, delivered, "handover")

    assert act(admin, admin, delivered, "inspection", {"damaged": True}).status_code == 422
    act(admin, admin, delivered, "inspection", {"damaged": True, "note": "Rota"})

    assert stock(admin, shirt) == [2, 2, STOCK]


def test_cancelling_frees_the_new_article(
    admin: Staff, delivered: Any, shirt: dict[str, Any]
) -> None:
    medium = shirt["variants"][MEDIUM]["id"]
    start(admin, delivered, medium)

    act(admin, admin, delivered, "cancellation", {"note": "Se queda con la S"})

    assert view(admin, delivered)["lines"][0]["choices"][0]["available"] == STOCK
    assert act(admin, admin, delivered, "handover").status_code == HTTPStatus.CONFLICT


def test_taking_the_purchase_back_cancels_the_visit(
    admin: Staff, client: TestClient, delivered: Any, shirt: dict[str, Any]
) -> None:
    start(admin, delivered, shirt["variants"][MEDIUM]["id"])

    ask(client, delivered)

    assert view(admin, delivered)["exchange"]["status"] == "cancelled"
    assert view(admin, delivered)["lines"] == []


def test_the_new_article_is_what_a_later_return_brings_back(
    admin: Staff, client: TestClient, delivered: Any, shirt: dict[str, Any]
) -> None:
    start(admin, delivered, shirt["variants"][MEDIUM]["id"])
    act(admin, admin, delivered, "handover")
    act(admin, admin, delivered, "inspection", {"damaged": False})
    ask(client, delivered)
    returned = admin.call("GET", "/returns").json()[0]["id"]

    admin.call("POST", f"/returns/{returned}/pickup")
    admin.call("POST", f"/returns/{returned}/inspection", {"damaged": False})

    assert stock(admin, shirt) == [STOCK, STOCK, STOCK]


def test_who_delivers_cannot_start_or_cancel_one(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    delivered: Any,
    shirt: dict[str, Any],
    outbox: Outbox,
    engine: Engine,
) -> None:
    start(admin, delivered, shirt["variants"][MEDIUM]["id"])
    email = "reparto@example.com"
    account(client, outbox, email)
    grant(engine, email, Role.WAREHOUSE)
    courier = Staff(client, sign_in(client, outbox, email))

    cancelled = act(courier, admin, delivered, "cancellation", {"note": "No"})

    assert cancelled.status_code == HTTPStatus.FORBIDDEN
    assert courier.call("GET", "/exchange-visits").json()[0]["new_option_values"] == {"Talle": "M"}
    assert act(courier, admin, delivered, "handover").status_code == HTTPStatus.NO_CONTENT
