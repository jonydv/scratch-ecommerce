"""Promotions: the best discount, and an old price that really was charged."""

from datetime import date, timedelta
from http import HTTPStatus
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import add, get, published

TODAY = date.today()


def promote(admin: Staff, target: str, value: int, **data: object) -> Any:
    body = {
        "name": "Oferta",
        "kind": "percent",
        "value": value,
        "scope": "product",
        "target_id": target,
        "first_day": str(TODAY - timedelta(days=2)),
        "last_day": str(TODAY + timedelta(days=2)),
        **data,
    }
    return admin.call("POST", "/promotions", body)


def age_prices(engine: Engine) -> None:
    """As if the prices had been set a month ago."""
    with engine.begin() as db:
        db.execute(text("ALTER TABLE price_history DISABLE TRIGGER price_history_append_only"))
        db.execute(text("UPDATE price_history SET created_at = created_at - interval '30 days'"))
        db.execute(text("ALTER TABLE price_history ENABLE TRIGGER price_history_append_only"))


def listed(client: TestClient) -> tuple[int, int | None]:
    [product] = get(client, "/store/products").json()["items"]
    return product["price_cents"], product["original_price_cents"]


def test_the_best_discount_wins_and_they_do_not_add_up(
    admin: Staff, client: TestClient, engine: Engine
) -> None:
    product = published(admin, "Taza")
    age_prices(engine)

    promote(admin, product["id"], 10)
    promote(admin, product["category_id"], 30, scope="category")

    assert listed(client) == (105_000, 150_000)


def test_the_cart_charges_the_promoted_price(
    admin: Staff, client: TestClient, engine: Engine
) -> None:
    product = published(admin, "Taza")
    age_prices(engine)
    promote(admin, product["id"], 100_000, kind="fixed_price")

    token = add(client, product["variants"][0]["id"], 2).json()["token"]

    assert get(client, "/cart", token).json()["subtotal_cents"] == 200_000


def test_a_price_raised_for_the_promotion_is_not_shown_as_old(
    admin: Staff, client: TestClient, engine: Engine
) -> None:
    product = published(admin, "Taza")
    age_prices(engine)
    promote(admin, product["id"], 70)

    admin.variant(product, price_cents=400_000)

    assert listed(client) == (120_000, 150_000)


def test_a_new_price_has_no_old_one(admin: Staff, client: TestClient) -> None:
    product = published(admin, "Taza")

    promote(admin, product["id"], 10)

    assert listed(client) == (135_000, None)


def test_an_ended_promotion_stops_applying(admin: Staff, client: TestClient) -> None:
    product = published(admin, "Taza")
    later = {
        "first_day": str(TODAY + timedelta(days=5)),
        "last_day": str(TODAY + timedelta(days=9)),
    }
    running = promote(admin, product["id"], 10).json()["id"]
    pending = promote(admin, product["id"], 80, **later).json()["id"]

    for promotion in (running, pending):
        response = admin.call("POST", f"/promotions/{promotion}/end")
        assert response.status_code == HTTPStatus.NO_CONTENT

    assert listed(client) == (150_000, None)
    assert [p["ended"] for p in admin.call("GET", "/promotions").json()][:2] == [True, True]


def test_bad_promotions_are_rejected(admin: Staff) -> None:
    product = published(admin, "Taza")
    yesterday = str(TODAY - timedelta(days=9))

    assert promote(admin, product["id"], 95).status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert promote(admin, product["id"], 10, last_day=yesterday).status_code == 422
    assert promote(admin, product["category_id"], 10).status_code == HTTPStatus.NOT_FOUND
