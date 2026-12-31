"""The botón de arrepentimiento, and the goods and money on their way back."""

from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.permissions import Role
from app.core.settings import get_settings
from app.main import API_PREFIX
from app.modules.returns.constants import MAX_REQUESTS_PER_WINDOW
from tests.helpers import Outbox
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_delivery import PROOF, route, step
from tests.test_delivery import paid as paid  # noqa: PLC0414
from tests.test_orders import ReplayTalo, cart_of, checkout, left, notice, order
from tests.test_orders import empty_carts as empty_carts  # noqa: PLC0414
from tests.test_orders import locality as locality  # noqa: PLC0414
from tests.test_orders import talo as talo  # noqa: PLC0414
from tests.test_orders import variant as variant  # noqa: PLC0414
from tests.test_staff import account, grant, sign_in

EMAIL = "comprador@example.com"
TOTAL = 350_000


@pytest.fixture
def unpaid(client: TestClient, talo: ReplayTalo, locality: str, variant: str) -> Any:
    return checkout(client, cart_of(client, variant), locality)


@pytest.fixture
def delivered(admin: Staff, paid: Any) -> Any:
    step(admin, paid, "preparation")
    step(admin, paid, "dispatch")
    step(admin, paid, "delivery", PROOF)
    return paid


def ask(client: TestClient, placed: Any, email: str = EMAIL) -> Any:
    """With the number and the email, as from the form."""
    number = order(client, placed)["number"]
    body = {"order_number": f"#{number.lower()}", "email": email}
    return client.post(f"{API_PREFIX}/store/returns", json=body)


def of_order(client: TestClient, placed: Any) -> Any:
    body = placed.json()
    url = f"{API_PREFIX}/store/orders/{body['order_id']}/return"
    return client.get(url, headers={"x-order-token": body["access_token"]}).json()


def procedure(admin: Staff) -> dict[str, Any]:
    return dict(admin.call("GET", "/returns").json()[0])


def act(staff: Staff, admin: Staff, name: str, body: object = None) -> Any:
    return staff.call("POST", f"/returns/{procedure(admin)['id']}/{name}", body)


def movements(engine: Engine) -> list[tuple[str, int]]:
    with engine.connect() as db:
        rows = db.execute(text("SELECT reason, quantity FROM stock_movements ORDER BY id DESC"))
        return [(row.reason, row.quantity) for row in rows]


def test_an_unpaid_order_is_cancelled_with_nothing_left_to_do(
    admin: Staff, client: TestClient, unpaid: Any, outbox: Outbox
) -> None:
    answer = ask(client, unpaid)

    assert answer.status_code == HTTPStatus.CREATED
    number = answer.json()["number"]
    assert answer.json()["status"] == "closed"
    assert order(client, unpaid)["status"] == "cancelled"
    assert left(client)
    assert number in outbox.sent[-1].subject
    assert procedure(admin)["step"] == "none"
    assert ask(client, unpaid).json()["number"] == number  # twice is the same procedure


def test_the_number_and_the_email_have_to_match(client: TestClient, unpaid: Any) -> None:
    wrong = ask(client, unpaid, "otra@example.com")
    unknown = client.post(
        f"{API_PREFIX}/store/returns", json={"order_number": "NADA2345", "email": EMAIL}
    )

    assert (wrong.status_code, unknown.status_code) == (HTTPStatus.NOT_FOUND,) * 2
    assert wrong.json()["message"] == unknown.json()["message"]
    assert order(client, unpaid)["status"] == "pending_payment"


def test_guessing_is_limited(client: TestClient, unpaid: Any) -> None:
    for _ in range(MAX_REQUESTS_PER_WINDOW):
        ask(client, unpaid, "otra@example.com")

    refused = ask(client, unpaid, "otra@example.com")

    assert refused.status_code == HTTPStatus.TOO_MANY_REQUESTS


def test_the_order_link_is_enough_and_nothing_else_is(client: TestClient, unpaid: Any) -> None:
    body = unpaid.json()
    url = f"{API_PREFIX}/store/orders/{body['order_id']}/return"

    refused = client.post(url, json={}, headers={"x-order-token": "guess"})
    assert refused.status_code == HTTPStatus.NOT_FOUND
    assert of_order(client, unpaid) == {"request": None, "can_request": True, "exchange": None}

    headers = {"x-order-token": body["access_token"]}
    assert client.post(url, json={"reason": "No lo quiero"}, headers=headers).is_success
    assert of_order(client, unpaid)["request"]["status"] == "closed"


def test_a_paid_order_is_cancelled_and_the_refund_recorded_once(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    paid: Any,
    outbox: Outbox,
    engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STORE_NOTIFICATIONS_EMAIL", "tienda@example.com")
    get_settings.cache_clear()
    step(admin, paid, "preparation")

    ask(client, paid)

    assert order(client, paid)["status"] == "cancelled"
    assert left(client)
    assert movements(engine)[0] == ("return", 1)
    assert route(admin) == []
    assert [mail.to for mail in outbox.sent[-2:]] == [EMAIL, "tienda@example.com"]
    waiting = procedure(admin)
    assert (waiting["step"], waiting["received_cents"]) == ("refund", TOTAL)
    assert step(admin, paid, "preparation").status_code == HTTPStatus.CONFLICT
    problems = admin.call("GET", "/orders?view=problem").json()["items"]
    assert [(o["status"], o["needs_review"]) for o in problems] == [("cancelled", True)]

    body = {"note": "Transferencia 123"}
    assert act(admin, admin, "refund", body).status_code == HTTPStatus.NO_CONTENT
    assert act(admin, admin, "refund", body).status_code == HTTPStatus.CONFLICT

    done = procedure(admin)
    assert (done["status"], done["refunded_cents"]) == ("refunded", TOTAL)
    assert order(client, paid)["payment"]["status"] == "refunded"
    assert "$ 3.500,00" in outbox.sent[-1].text
    assert admin.call("GET", "/orders?view=problem").json()["items"] == []


def test_on_the_way_it_is_brought_back_instead_of_handed_over(
    admin: Staff, client: TestClient, paid: Any, outbox: Outbox, engine: Engine
) -> None:
    step(admin, paid, "preparation")
    step(admin, paid, "dispatch")

    ask(client, paid)

    assert procedure(admin)["step"] == "wait_for_courier"
    assert route(admin)[0]["withdrawn"]
    assert step(admin, paid, "delivery", PROOF).status_code == HTTPStatus.CONFLICT
    step(admin, paid, "failure", {"reason": "Lo traigo de vuelta"})
    assert not any("No pudimos entregar" in subject for subject in outbox.subjects())
    assert route(admin) == []
    assert step(admin, paid, "dispatch").status_code == HTTPStatus.CONFLICT
    assert step(admin, paid, "return", {"reason": "x"}).status_code == HTTPStatus.CONFLICT
    assert procedure(admin)["step"] == "inspect"

    unsaid = act(admin, admin, "inspection", {"damaged": True})
    assert unsaid.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    act(admin, admin, "inspection", {"damaged": True, "note": "Llegó rota"})

    assert order(client, paid)["status"] == "returned"
    assert not left(client)  # a damaged one is not sold again
    assert procedure(admin)["step"] == "refund"


def test_a_delivered_order_is_picked_up_inspected_and_refunded(
    admin: Staff, client: TestClient, delivered: Any, outbox: Outbox, engine: Engine
) -> None:
    answer = ask(client, delivered).json()

    assert answer["pickup_date"]
    assert "pasamos a retirar" in outbox.sent[-1].subject
    assert order(client, delivered)["status"] == "delivered"
    assert [p["number"] for p in admin.call("GET", "/pickups").json()] == [answer["number"]]
    early = act(admin, admin, "refund", {"note": "antes"})
    assert early.status_code == HTTPStatus.CONFLICT

    act(admin, admin, "pickup-failure", {"note": "No había nadie"})
    assert "nueva fecha" in outbox.sent[-1].subject
    act(admin, admin, "pickup")
    assert admin.call("GET", "/pickups").json() == []
    act(admin, admin, "inspection", {"damaged": False})

    assert order(client, delivered)["status"] == "returned"
    assert left(client)
    assert movements(engine)[0] == ("return", 1)
    act(admin, admin, "refund", {"note": "Transferencia 123"})
    assert procedure(admin)["status"] == "refunded"


@pytest.mark.parametrize(("days", "accepted"), [(10, True), (11, False)])
def test_there_are_ten_days_from_the_delivery(
    client: TestClient,
    delivered: Any,
    monkeypatch: pytest.MonkeyPatch,
    days: int,
    accepted: bool,
) -> None:
    moment = datetime.now(UTC) + timedelta(days=days)
    monkeypatch.setattr("app.modules.returns.service.utc_now", lambda: moment)

    assert of_order(client, delivered)["can_request"] is accepted
    answer = ask(client, delivered)

    assert answer.is_success is accepted
    if not accepted:
        assert answer.json()["code"] == "RETURN_TOO_LATE"


def test_who_changes_their_mind_keeps_it_and_can_ask_again(
    admin: Staff, client: TestClient, delivered: Any
) -> None:
    first = ask(client, delivered).json()

    closed = act(admin, admin, "closure", {"note": "Se lo queda"})

    assert closed.status_code == HTTPStatus.NO_CONTENT
    assert of_order(client, delivered) == {"request": None, "can_request": True, "exchange": None}
    assert ask(client, delivered).json()["number"] != first["number"]


def test_money_that_arrives_after_cancelling_is_not_lost(
    admin: Staff, client: TestClient, unpaid: Any, talo: ReplayTalo
) -> None:
    ask(client, unpaid)

    notice(client, talo.pay())

    assert order(client, unpaid)["status"] == "cancelled"
    problems = admin.call("GET", "/orders?view=problem").json()["items"]
    assert [o["needs_review"] for o in problems] == [True]
    assert (procedure(admin)["status"], procedure(admin)["step"]) == ("approved", "refund")
    act(admin, admin, "refund", {"note": "Devuelta"})
    assert admin.call("GET", "/orders?view=problem").json()["items"] == []


@pytest.mark.parametrize("role", [Role.WAREHOUSE, Role.FINANCE, Role.STORE_MANAGER])
def test_only_the_admin_records_a_refund(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    paid: Any,
    outbox: Outbox,
    engine: Engine,
    role: Role,
) -> None:
    ask(client, paid)
    email = "otro@example.com"
    account(client, outbox, email)
    grant(engine, email, role)
    other = Staff(client, sign_in(client, outbox, email))

    refused = act(other, admin, "refund", {"note": "x"})

    assert refused.status_code == HTTPStatus.FORBIDDEN
    listed = other.call("GET", "/returns").json()
    assert (listed[0]["received_cents"] is None) is (role == Role.WAREHOUSE)


def test_talo_sends_the_money_back(
    admin: Staff, client: TestClient, paid: Any, talo: ReplayTalo, outbox: Outbox
) -> None:
    ask(client, paid)

    assert act(admin, admin, "talo-refund").status_code == HTTPStatus.NO_CONTENT
    assert act(admin, admin, "talo-refund").status_code == HTTPStatus.CONFLICT

    done = procedure(admin)
    assert (done["status"], done["refunded_cents"]) == ("refunded", TOTAL)
    assert done["refund_note"].startswith("Talo ")
    assert order(client, paid)["payment"]["status"] == "refunded"
    assert "devolvimos" in outbox.sent[-1].subject
    assert talo.refunds_sent == 1


def test_a_pending_refund_ends_when_talo_says_so(
    admin: Staff, client: TestClient, paid: Any, talo: ReplayTalo, outbox: Outbox
) -> None:
    talo.refund_status = "PENDING"
    ask(client, paid)
    act(admin, admin, "talo-refund")

    assert procedure(admin)["step"] == "wait_for_refund"
    by_hand = act(admin, admin, "refund", {"note": "no dos veces"})
    assert by_hand.status_code == HTTPStatus.CONFLICT
    assert not any("devolvimos" in subject for subject in outbox.subjects())
    talo.refund_status = "SUCCESS"

    assert of_order(client, paid)["request"]["status"] == "refunded"
    assert "devolvimos" in outbox.sent[-1].subject
    assert talo.refunds_sent == 1


def test_a_failed_refund_can_be_tried_again(
    admin: Staff, client: TestClient, paid: Any, talo: ReplayTalo
) -> None:
    talo.refund_status = "PENDING"
    ask(client, paid)
    act(admin, admin, "talo-refund")
    talo.refund_status = "FAILED"

    failed = procedure(admin)
    assert (failed["step"], failed["refund_failed"]) == ("refund", True)

    talo.refund_status = "SUCCESS"
    act(admin, admin, "talo-refund")
    assert procedure(admin)["status"] == "refunded"


def test_a_refused_refund_leaves_the_procedure_as_it_was(
    admin: Staff, client: TestClient, paid: Any, talo: ReplayTalo
) -> None:
    talo.refuses_refunds = True
    ask(client, paid)

    refused = act(admin, admin, "talo-refund")

    assert refused.json()["code"] == "REFUND_UNAVAILABLE"
    assert procedure(admin)["step"] == "refund"


def test_a_refund_whose_answer_was_lost_is_not_sent_again(
    admin: Staff, client: TestClient, paid: Any, talo: ReplayTalo
) -> None:
    talo.loses_refund_answers = True
    ask(client, paid)

    assert act(admin, admin, "talo-refund").status_code == HTTPStatus.NO_CONTENT

    assert procedure(admin)["status"] == "refunded"
    assert talo.refunds_sent == 1


@pytest.mark.parametrize("role", [Role.FINANCE, Role.STORE_MANAGER])
def test_only_the_admin_sends_money_back(  # noqa: PLR0913, PLR0917
    admin: Staff,
    client: TestClient,
    paid: Any,
    talo: ReplayTalo,
    outbox: Outbox,
    engine: Engine,
    role: Role,
) -> None:
    ask(client, paid)
    email = "otro@example.com"
    account(client, outbox, email)
    grant(engine, email, role)
    other = Staff(client, sign_in(client, outbox, email))

    assert act(other, admin, "talo-refund").status_code == HTTPStatus.FORBIDDEN
    assert talo.refunds_sent == 0
