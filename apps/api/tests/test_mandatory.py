"""
Cases of docs/plan/12-testing-and-deployment.md that no other file covers: the store does
not open if one of them fails.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http import HTTPStatus
from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.main import API_PREFIX
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_orders import ReplayTalo, cart_of, checkout
from tests.test_orders import empty_carts as empty_carts  # noqa: PLC0414
from tests.test_orders import locality as locality  # noqa: PLC0414
from tests.test_orders import talo as talo  # noqa: PLC0414
from tests.test_store import published

BUYERS = 20


def rows(engine: Engine, table: str) -> int:
    with engine.connect() as db:
        return int(db.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())  # noqa: S608


def at_once(calls: list[Callable[[], Any]]) -> list[Any]:
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(lambda call: call(), calls))


def test_the_last_unit_is_sold_once(
    admin: Staff, client: TestClient, engine: Engine, talo: ReplayTalo, locality: str
) -> None:
    variant = published(admin, "Última", stock=1)["variants"][0]["id"]
    carts = [cart_of(client, variant) for _ in range(BUYERS)]

    answers = at_once(
        [
            partial(checkout, client, cart, locality, email=f"c{n}@example.com")
            for n, cart in enumerate(carts)
        ]
    )

    placed = [a for a in answers if a.status_code == HTTPStatus.CREATED]
    assert len(placed) == 1
    refused = {a.json()["code"] for a in answers if a not in placed}
    assert refused == {"INSUFFICIENT_STOCK"}
    assert rows(engine, "orders") == 1
    assert rows(engine, "stock_reservations") == 1


def test_the_same_confirmation_sent_twice_at_once_is_one_order(
    admin: Staff, client: TestClient, engine: Engine, talo: ReplayTalo, locality: str
) -> None:
    variant = published(admin, "Doble", stock=5)["variants"][0]["id"]
    cart = cart_of(client, variant)
    key = str(uuid4())

    answers = at_once(
        [lambda: checkout(client, cart, locality, idempotency_key=key) for _ in range(5)]
    )

    assert rows(engine, "orders") == 1
    assert {a.status_code for a in answers} == {HTTPStatus.CREATED}


def test_no_route_of_the_staff_answers_without_a_session(client: TestClient) -> None:
    app = client.app
    assert isinstance(app, FastAPI)
    paths = app.openapi()["paths"]
    open_to_all = {f"{API_PREFIX}/staff/sessions", f"{API_PREFIX}/staff/sessions/verification"}
    checked = 0

    for path, operations in paths.items():
        if not path.startswith(f"{API_PREFIX}/staff/") or path in open_to_all:
            continue
        url = path
        while "{" in url:
            start, end = url.index("{"), url.index("}")
            url = url[:start] + str(uuid4()) + url[end + 1 :]
        for method in operations:
            # A body that is not valid may be refused first: never an answer with data.
            answer = client.request(method.upper(), url, json={})
            assert answer.status_code in (
                HTTPStatus.UNAUTHORIZED,
                HTTPStatus.UNPROCESSABLE_ENTITY,
            ), f"{method} {path}: {answer.status_code}"
            checked += 1

    assert checked > 40


def test_more_visitors_than_database_connections_are_all_answered(
    admin: Staff, client: TestClient
) -> None:
    published(admin, "Concurrida")

    answers = at_once([partial(client.get, f"{API_PREFIX}/store/products")] * 100)

    assert {a.status_code for a in answers} == {HTTPStatus.OK}
