"""Sorting and filtering what the store lists."""

from http import HTTPStatus

from fastapi.testclient import TestClient

from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import get


def test_unknown_order_is_refused(client: TestClient) -> None:
    response = get(client, "/store/products?sort=cheapest")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_sorted_by_price(admin: Staff, client: TestClient) -> None:
    for sort, direction in (("price_asc", False), ("price_desc", True)):
        items = get(client, f"/store/products?sort={sort}").json()["items"]
        prices = [item["price_cents"] for item in items]

        assert prices == sorted(prices, reverse=direction)
