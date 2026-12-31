"""Checkout, reservations and payment. Talo's answers were recorded in its sandbox."""

import json
from collections.abc import Callable, Iterator
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.dependencies import CART_HEADER
from app.integrations.talo import TaloClient
from app.main import API_PREFIX
from tests.helpers import Outbox
from tests.test_addresses import signed_in
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import add, published

RECORDED = Path(__file__).parent / "fixtures" / "talo"
FEE = 200_000


class ReplayTalo:
    """Answers with what the sandbox answered, about the payment that was asked for."""

    def __init__(self) -> None:
        self.payments: dict[str, dict[str, Any]] = {}
        self.down = False
        # What happens to a refund: how it ends, and whether the answer gets back.
        self.refund_status = "SUCCESS"
        self.refuses_refunds = False
        self.loses_refund_answers = False
        self.refunds_sent = 0

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if self.down:
            return httpx2.Response(HTTPStatus.SERVICE_UNAVAILABLE)
        path = request.url.path
        if path.endswith("/tokens"):
            return httpx2.Response(HTTPStatus.OK, json={"data": {"token": "TL-test"}})
        if request.method == "PUT":
            return httpx2.Response(HTTPStatus.OK, json={})
        if path.endswith("/refunds"):
            return self._refund(path.split("/")[-2])
        if request.method == "POST":
            asked = json.loads(request.content)
            payment_id = f"VAR-test-user-{asked['external_id']}"
            self.payments.setdefault(payment_id, {"asked": asked, "state": "pending", "paid": None})
        else:
            payment_id = path.rsplit("/", 1)[1]
        return httpx2.Response(HTTPStatus.OK, json=self._answer(payment_id))

    def _refund(self, payment_id: str) -> httpx2.Response:
        if self.refuses_refunds:
            return httpx2.Response(HTTPStatus.CONFLICT, json={"message": "payment.not.refundable"})
        self.refunds_sent += 1
        self.payments[payment_id]["refunded"] = True
        if self.loses_refund_answers:
            return httpx2.Response(HTTPStatus.BAD_GATEWAY)
        return httpx2.Response(HTTPStatus.OK, json={})

    def _answer(self, payment_id: str) -> dict[str, Any]:
        mine = self.payments[payment_id]
        body: dict[str, Any] = json.loads((RECORDED / f"{mine['state']}.json").read_text("utf-8"))
        data = body["data"]
        data["id"], data["external_id"] = payment_id, mine["asked"]["external_id"]
        data["price"]["amount"] = mine["asked"]["price"]["amount"]
        if mine["paid"] is not None:
            data["transaction_fields"]["total_paid"]["amount"] = mine["paid"]
        if mine.get("refunded"):
            refund = json.loads((RECORDED / "refund.json").read_text("utf-8"))
            refund["amount"], refund["refund_status"] = mine["paid"], self.refund_status
            data["refunds"] = [refund]
        return body

    def pay(self, state: str = "success", amount: float | None = None) -> str:
        """What a transfer to the only payment would leave."""
        (payment_id, mine), *_ = self.payments.items()
        mine["state"] = state
        mine["paid"] = amount if amount is not None else mine["asked"]["price"]["amount"]
        return payment_id


@pytest.fixture
def talo(monkeypatch: pytest.MonkeyPatch) -> ReplayTalo:
    replay = ReplayTalo()
    client = TaloClient(
        "https://talo.test", "u", "id", "secret", transport=httpx2.MockTransport(replay)
    )
    monkeypatch.setattr("app.modules.payments.service.get_talo_client", lambda: client)
    return replay


@pytest.fixture
def locality(admin: Staff) -> Iterator[str]:
    first = admin.call("GET", "/localities").json()[0]
    body = {"weekdays": [1, 4], "fee_cents": FEE, "is_active": True}
    admin.call("PUT", f"/localities/{first['id']}", body)
    yield str(first["id"])
    # Localities are not emptied between tests.
    admin.call("PUT", f"/localities/{first['id']}", {"weekdays": first["weekdays"]})


def cart_of(client: TestClient, variant: str, quantity: int = 1) -> str:
    return str(add(client, variant, quantity).json()["token"])


def checkout(client: TestClient, cart: str, locality_id: str, **changes: object) -> Any:
    body = {
        "idempotency_key": str(uuid4()),
        "email": "Comprador@example.com",
        "full_name": "Ana Pérez",
        "locality_id": locality_id,
        "street": "Los Álamos",
        "reference": "Portón verde",
        "phone": "2656 123456",
        "expected_total_cents": 150_000 + FEE,
        **changes,
    }
    return client.post(f"{API_PREFIX}/store/orders", json=body, headers={CART_HEADER: cart})


def order(client: TestClient, placed: Any) -> Any:
    body = placed.json()
    url = f"{API_PREFIX}/store/orders/{body['order_id']}"
    return client.get(url, headers={"x-order-token": body["access_token"]}).json()


def notice(client: TestClient, payment_id: str) -> Any:
    return client.post("/webhooks/talo", json={"paymentId": payment_id}, headers={})


def left(client: TestClient) -> bool:
    return bool(client.get(f"{API_PREFIX}/store/products").json()["items"][0]["available"])


@pytest.fixture
def variant(admin: Staff) -> str:
    return str(published(admin, "Taza", stock=1)["variants"][0]["id"])


@pytest.fixture(autouse=True)
def empty_carts(admin: Staff, engine: Engine) -> None:
    with engine.begin() as db:
        db.execute(text("TRUNCATE carts, cart_items"))


def test_an_order_holds_the_stock_and_asks_for_a_transfer(
    client: TestClient, talo: ReplayTalo, locality: str, variant: str, outbox: Outbox
) -> None:
    cart = cart_of(client, variant)

    placed = checkout(client, cart, locality)
    seen = order(client, placed)

    assert placed.status_code == HTTPStatus.CREATED
    assert (seen["status"], seen["total_cents"], seen["shipping_cents"]) == (
        "pending_payment",
        150_000 + FEE,
        FEE,
    )
    assert seen["payment"]["cvu"] and seen["payment"]["alias"]
    assert not left(client)
    assert client.get(f"{API_PREFIX}/cart", headers={CART_HEADER: cart}).json()["lines"] == []
    assert seen["payment"]["alias"] in outbox.sent[-1].text
    assert "$ 3.500,00" in outbox.sent[-1].text


def test_the_same_form_sent_twice_makes_one_order(
    client: TestClient, talo: ReplayTalo, locality: str, variant: str
) -> None:
    cart, key = cart_of(client, variant), str(uuid4())

    first = checkout(client, cart, locality, idempotency_key=key).json()
    second = checkout(client, cart, locality, idempotency_key=key).json()

    assert first == second
    assert len(talo.payments) == 1


def test_the_order_is_private(
    client: TestClient, talo: ReplayTalo, locality: str, variant: str
) -> None:
    placed = checkout(client, cart_of(client, variant), locality).json()
    url = f"{API_PREFIX}/store/orders/{placed['order_id']}"

    assert client.get(url).status_code == HTTPStatus.NOT_FOUND
    assert client.get(url, headers={"x-order-token": "guess"}).status_code == HTTPStatus.NOT_FOUND


def test_a_paid_transfer_confirms_the_order(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    outbox: Outbox,
    engine: Engine,
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)

    notice(client, talo.pay())
    seen = order(client, placed)

    assert (seen["status"], seen["payment"]["status"]) == ("paid", "approved")
    assert "Confirmamos el pago" in outbox.sent[-1].subject
    listed = admin.call("GET", "/orders").json()["items"]
    assert [(o["status"], o["needs_review"]) for o in listed] == [("paid", False)]
    with engine.connect() as db:
        sales = db.execute(text("SELECT quantity FROM stock_movements WHERE reason = 'sale'"))
        assert sales.scalars().all() == [-1]
    assert not left(client)


def test_a_notice_alone_confirms_nothing(
    client: TestClient, talo: ReplayTalo, locality: str, variant: str
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)
    (payment_id,) = talo.payments

    assert notice(client, payment_id).status_code == HTTPStatus.NO_CONTENT
    assert notice(client, "made-up").status_code == HTTPStatus.NO_CONTENT
    assert order(client, placed)["status"] == "pending_payment"


@pytest.mark.parametrize(("state", "paid"), [("underpaid", 400), ("overpaid", 9000)])
def test_another_amount_waits_for_a_person(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    state: str,
    paid: int,
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)
    order_id = placed.json()["order_id"]

    notice(client, talo.pay(state, paid))
    seen = admin.call("GET", f"/orders/{order_id}").json()
    assert (seen["status"], seen["needs_review"]) == ("pending_payment", True)

    url = f"/orders/{order_id}/confirmation"
    assert admin.call("POST", url, {"reason": "Se acordó con el cliente"}).status_code == 204
    after = admin.call("GET", f"/orders/{order_id}").json()
    assert (after["status"], after["payment"]["status"]) == ("paid", "approved")
    assert after["history"][-1]["by_staff"]


def test_nothing_is_confirmed_without_money(
    admin: Staff, client: TestClient, talo: ReplayTalo, locality: str, variant: str
) -> None:
    order_id = checkout(client, cart_of(client, variant), locality).json()["order_id"]

    refused = admin.call("POST", f"/orders/{order_id}/confirmation", {"reason": "Porque sí"})

    assert refused.status_code == HTTPStatus.CONFLICT


@pytest.fixture
def next_day(monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """Past the deadline of an order placed now."""

    def move() -> None:
        from app.core.clock import utc_now  # noqa: PLC0415

        moment = utc_now() + timedelta(hours=25)
        for module in ("orders.service", "inventory.service", "payments.service"):
            monkeypatch.setattr(f"app.modules.{module}.utc_now", lambda: moment)

    return move


def test_an_unpaid_order_expires_and_frees_the_stock(
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    next_day: Callable[[], None],
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)

    next_day()

    assert order(client, placed)["status"] == "expired"
    assert left(client)


def test_a_late_payment_revives_the_order_if_there_is_stock(
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    next_day: Callable[[], None],
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)
    next_day()
    order(client, placed)

    notice(client, talo.pay())

    assert order(client, placed)["status"] == "paid"


def test_the_order_survives_a_provider_that_is_down(
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    talo.down = True
    placed = checkout(client, cart_of(client, variant), locality)
    assert order(client, placed)["payment"]["cvu"] == ""

    talo.down = False

    assert order(client, placed)["payment"]["cvu"]


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"expected_total_cents": 1}, "PRICE_CHANGED"),
        ({"at": str(uuid4())}, "DELIVERY_UNAVAILABLE"),
    ],
)
def test_the_server_works_everything_out_again(  # noqa: PLR0913, PLR0917
    client: TestClient,
    talo: ReplayTalo,
    locality: str,
    variant: str,
    changes: dict[str, object],
    code: str,
) -> None:
    where = str(changes.pop("at", locality))
    refused = checkout(client, cart_of(client, variant), where, **changes)

    assert refused.json()["code"] == code
    assert left(client)


def test_the_last_unit_is_sold_once(
    client: TestClient, talo: ReplayTalo, locality: str, variant: str
) -> None:
    first, second = cart_of(client, variant), cart_of(client, variant)

    assert checkout(client, first, locality).status_code == HTTPStatus.CREATED
    assert checkout(client, second, locality).json()["code"] == "INSUFFICIENT_STOCK"


def test_free_delivery_from_an_amount(
    admin: Staff, client: TestClient, talo: ReplayTalo, locality: str, variant: str
) -> None:
    body = {"weekdays": [1], "fee_cents": FEE, "free_from_cents": 150_000, "is_active": True}
    admin.call("PUT", f"/localities/{locality}", body)

    placed = checkout(client, cart_of(client, variant), locality, expected_total_cents=150_000)

    assert order(client, placed)["shipping_cents"] == 0


def test_without_credentials_there_are_no_orders(
    client: TestClient, locality: str, variant: str
) -> None:
    refused = checkout(client, cart_of(client, variant), locality)

    assert refused.json()["code"] == "PAYMENTS_UNAVAILABLE"


@pytest.mark.usefixtures("talo")
def test_an_order_keeps_the_point_and_can_save_the_address(
    client: TestClient, outbox: Outbox, admin: Staff, locality: str
) -> None:
    ana = signed_in(client, outbox, "bea@example.com")
    variant = str(published(admin, "Taza", stock=2)["variants"][0]["id"])
    point = {"latitude": -32.501, "longitude": -64.987}

    for _ in range(2):  # the same address twice is kept once
        cart = cart_of(client, variant)
        body = {
            "idempotency_key": str(uuid4()),
            "email": "bea@example.com",
            "full_name": "Ana Pérez",
            "locality_id": locality,
            "street": "Los Álamos",
            "reference": "Portón verde",
            "phone": "2656 123456",
            "expected_total_cents": 150_000 + FEE,
            "save_address": True,
            **point,
        }
        headers = {CART_HEADER: cart, **ana}
        placed = client.post(f"{API_PREFIX}/store/orders", json=body, headers=headers)
        assert placed.status_code == HTTPStatus.CREATED, placed.json()

    saved = client.get(f"{API_PREFIX}/users/me/addresses", headers=ana).json()
    assert [(a["street"], a["latitude"]) for a in saved] == [("Los Álamos", -32.501)]
    detail = admin.call("GET", f"/orders/{placed.json()['order_id']}").json()
    assert (detail["latitude"], detail["longitude"]) == (-32.501, -64.987)


def test_without_an_account_nothing_is_saved(
    client: TestClient, talo: ReplayTalo, admin: Staff, locality: str, variant: str
) -> None:
    placed = checkout(client, cart_of(client, variant), locality, save_address=True)

    assert placed.status_code == HTTPStatus.CREATED
    detail = admin.call("GET", f"/orders/{placed.json()['order_id']}").json()
    assert detail["latitude"] is None
