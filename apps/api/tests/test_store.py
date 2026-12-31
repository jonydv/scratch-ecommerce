"""The store as a visitor sees it: catalogue, search, cart and delivery."""

from datetime import UTC, date, datetime
from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.dependencies import CART_HEADER
from app.main import API_PREFIX
from app.modules.shipping.service import next_delivery
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)


@pytest.fixture(autouse=True)
def empty_carts(admin: Staff, engine: Engine) -> None:
    with engine.begin() as db:
        db.execute(text("TRUNCATE carts, cart_items"))


def published(admin: Staff, name: str, *, stock: int = 3, **data: object) -> dict[str, Any]:
    product = admin.product(
        name=name, category_id=admin.category(f"Rubro {name}"), description="Algodón.", **data
    )
    for index in range(len(product["variants"])):
        admin.variant(product, index)
        admin.stock(product, stock, index)
    assert admin.status(product, "published").status_code == HTTPStatus.NO_CONTENT
    return dict(admin.read(product["id"]))


def get(client: TestClient, path: str, token: str = "") -> Any:
    return client.get(f"{API_PREFIX}{path}", headers={CART_HEADER: token})


def add(client: TestClient, variant_id: str, quantity: int = 1, token: str = "") -> Any:
    body = {"variant_id": variant_id, "quantity": quantity}
    return client.post(f"{API_PREFIX}/cart/items", json=body, headers={CART_HEADER: token})


def test_only_published_products_are_shown(admin: Staff, client: TestClient) -> None:
    published(admin, "Remera")
    admin.product(name="Borrador")

    listed = get(client, "/store/products").json()["items"]

    assert [(p["name"], p["price_cents"], p["available"]) for p in listed] == [
        ("Remera", 150_000, True)
    ]
    assert [c["name"] for c in get(client, "/store/categories").json()] == ["Rubro Remera"]
    assert get(client, "/store/products/borrador").status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize(
    ("query", "found"),
    [("camion", True), ("CAMIÓN juguete", True), ("juguete avión", False), ("100%", False)],
)
def test_search_ignores_accents(admin: Staff, client: TestClient, query: str, found: bool) -> None:
    published(admin, "Camión de juguete")

    items = client.get(f"{API_PREFIX}/store/products", params={"q": query}).json()["items"]

    assert bool(items) is found


def test_a_category_lists_only_its_products(admin: Staff, client: TestClient) -> None:
    published(admin, "Remera")
    published(admin, "Taza")

    items = get(client, "/store/products?category=rubro-taza").json()["items"]

    assert [p["name"] for p in items] == ["Taza"]


def test_a_variant_without_stock_is_shown_as_unavailable(admin: Staff, client: TestClient) -> None:
    published(admin, "Remera", stock=0, options=[{"name": "Talle", "values": ["S"]}])

    product = get(client, "/store/products/remera").json()

    assert [v["available"] for v in product["variants"]] == [False]


def test_the_cart_adds_up_and_respects_the_stock(admin: Staff, client: TestClient) -> None:
    variant = published(admin, "Taza")["variants"][0]["id"]

    token = add(client, variant, 2).json()["token"]
    refused = add(client, variant, 2, token)
    cart = get(client, "/cart", token).json()

    assert refused.json()["code"] == "INSUFFICIENT_STOCK"
    assert cart["subtotal_cents"] == 300_000
    assert [(line["quantity"], line["available"]) for line in cart["lines"]] == [(2, True)]


def test_a_cart_follows_the_catalogue(admin: Staff, client: TestClient) -> None:
    product = published(admin, "Taza")
    variant = product["variants"][0]["id"]
    token = add(client, variant, 3).json()["token"]

    admin.stock(product, -2)
    short = get(client, "/cart", token).json()
    admin.status(product, "draft")
    gone = get(client, "/cart", token).json()

    assert (short["subtotal_cents"], short["lines"][0]["available"]) == (0, False)
    assert (gone["lines"], gone["removed"]) == ([], 1)


def test_a_line_can_be_changed_and_taken_out(admin: Staff, client: TestClient) -> None:
    variant = published(admin, "Taza")["variants"][0]["id"]
    token = add(client, variant).json()["token"]
    url = f"{API_PREFIX}/cart/items/{variant}"

    client.put(url, json={"quantity": 3}, headers={CART_HEADER: token})
    assert get(client, "/cart", token).json()["lines"][0]["quantity"] == 3
    client.put(url, json={"quantity": 0}, headers={CART_HEADER: token})

    assert get(client, "/cart", token).json()["lines"] == []


def test_an_unknown_token_sees_an_empty_cart(client: TestClient) -> None:
    assert get(client, "/cart", "made-up").json() == {
        "lines": [],
        "subtotal_cents": 0,
        "removed": 0,
    }


@pytest.mark.parametrize(
    ("weekdays", "now", "expected"),
    [
        ([1, 4], datetime(2026, 12, 29, 15, tzinfo=UTC), date(2027, 1, 1)),
        ([3], datetime(2026, 12, 31, 15, tzinfo=UTC), date(2027, 1, 7)),
        # Monday 17:59 in San Luis: still in time for Tuesday.
        ([1], datetime(2026, 12, 28, 20, 59, tzinfo=UTC), date(2026, 12, 29)),
        # Monday 18:00: past the cut-off, so the Tuesday after.
        ([1], datetime(2026, 12, 28, 21, tzinfo=UTC), date(2027, 1, 5)),
        # Still Monday in San Luis, although it is Tuesday in UTC.
        ([2], datetime(2026, 12, 29, 1, tzinfo=UTC), date(2026, 12, 30)),
        ([], datetime(2026, 12, 29, tzinfo=UTC), None),
    ],
)
def test_the_next_delivery_is_after_today(
    weekdays: list[int], now: datetime, expected: date | None
) -> None:
    assert next_delivery(weekdays, now) == expected


def test_the_fee_of_a_locality_is_set_in_the_backoffice(admin: Staff, client: TestClient) -> None:
    locality = admin.call("GET", "/localities").json()[0]
    assert locality["fee_cents"] is None
    body = {"weekdays": [4, 1, 4], "fee_cents": 200_000, "is_active": True}

    assert admin.call("PUT", f"/localities/{locality['id']}", body).status_code == 204

    option = get(client, "/store/delivery-options").json()[0]
    assert (option["name"], option["fee_cents"]) == (locality["name"], 200_000)
    assert admin.call("GET", "/localities").json()[0]["weekdays"] == [1, 4]
    admin.call("PUT", f"/localities/{locality['id']}", {"weekdays": locality["weekdays"]})


def test_the_search_reads_the_words_and_not_the_format(admin: Staff, client: TestClient) -> None:
    product = published(admin, "Remera Lisa")
    data = {"name": "Remera Lisa", "category_id": product["category_id"]}
    description = '<p>Puro <strong>algodón</strong></p><p onclick="x()">peinado</p>'

    admin.call("PUT", f"/products/{product['id']}", {**data, "description": description})

    shown = get(client, f"/store/products/{product['slug']}").json()
    assert shown["description"] == "<p>Puro <strong>algodón</strong></p><p>peinado</p>"
    assert shown["description_text"] == "Puro algodón peinado"
    assert get(client, "/store/products?q=algodon+peinado").json()["items"]
    assert not get(client, "/store/products?q=strong").json()["items"]
