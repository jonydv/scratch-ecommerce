"""
The real sandbox, from checkout to a confirmed order. Run it on any change to payments:

    TALO_SANDBOX_TESTS=1 uv run pytest tests/test_talo_sandbox.py

It takes the four TALO_ variables from the .env file of the repository.
"""

import os
import time
from http import HTTPStatus
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.core.settings import get_settings
from app.integrations.talo import get_talo_client
from app.main import API_PREFIX
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_orders import FEE, cart_of, checkout, order
from tests.test_orders import empty_carts as empty_carts  # noqa: PLC0414
from tests.test_orders import locality as locality  # noqa: PLC0414
from tests.test_orders import variant as variant  # noqa: PLC0414

pytestmark = pytest.mark.skipif(
    not os.environ.get("TALO_SANDBOX_TESTS"), reason="needs the Talo sandbox"
)

SANDBOX = "https://sandbox-api.talo.com.ar"
ENV_FILE = Path(__file__).parents[3] / ".env"


@pytest.fixture
def sandbox(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    values = dict(line.split("=", 1) for line in lines if line.startswith("TALO_"))
    for name, value in values.items():
        monkeypatch.setenv(name, value.strip())
    assert values["TALO_API_BASE_URL"].strip().rstrip("/") == SANDBOX
    # The app is already built by now, with the settings of the other tests.
    get_settings.cache_clear()
    get_talo_client.cache_clear()
    return {name: value.strip() for name, value in values.items()}


def transfer(values: dict[str, str], cvu: str, amount: float) -> None:
    """The simulator of the sandbox: https://docs.talo.com.ar/sandbox/simulator"""
    credentials = {
        "client_id": values["TALO_CLIENT_ID"],
        "client_secret": values["TALO_CLIENT_SECRET"],
    }
    with httpx2.Client(base_url=SANDBOX, timeout=20) as talo:
        answer = talo.post(f"/users/{values['TALO_USER_ID']}/tokens", json=credentials)
        token = answer.json()["data"]["token"]
        sent = talo.post(
            f"/cvu/{cvu}/faucet",
            json={"amount": amount},
            headers={"Authorization": f"Bearer {token}"},
        )
        sent.raise_for_status()


def test_a_transfer_in_the_sandbox_confirms_the_order(
    sandbox: dict[str, str],
    admin: Staff,
    client: TestClient,
    locality: str,
    variant: str,
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)
    seen = order(client, placed)
    assert seen["payment"]["cvu"], "Talo gave no account to transfer to"

    transfer(sandbox, seen["payment"]["cvu"], (150_000 + FEE) / 100)
    order_id = placed.json()["order_id"]
    for _ in range(15):
        # A person in the backoffice looking at it asks Talo each time.
        status = admin.call("GET", f"/orders/{order_id}").json()["status"]
        if status == "paid":
            break
        time.sleep(2)
    assert status == "paid"
    get_talo_client.cache_clear()


def test_a_paid_order_taken_back_is_refunded_by_the_sandbox(
    sandbox: dict[str, str],
    admin: Staff,
    client: TestClient,
    locality: str,
    variant: str,
) -> None:
    placed = checkout(client, cart_of(client, variant), locality)
    seen = order(client, placed)
    transfer(sandbox, seen["payment"]["cvu"], (150_000 + FEE) / 100)
    order_id = placed.json()["order_id"]
    for _ in range(15):
        if admin.call("GET", f"/orders/{order_id}").json()["status"] == "paid":
            break
        time.sleep(2)
    body = {"order_number": seen["number"], "email": "comprador@example.com"}
    assert client.post(f"{API_PREFIX}/store/returns", json=body).is_success
    procedure = admin.call("GET", f"/orders/{order_id}/return").json()

    sent = admin.call("POST", f"/returns/{procedure['id']}/talo-refund")

    assert sent.status_code == HTTPStatus.NO_CONTENT, sent.json()
    for _ in range(15):
        after = admin.call("GET", f"/orders/{order_id}/return").json()
        if after["status"] == "refunded":
            break
        time.sleep(2)
    assert (after["status"], after["refunded_cents"]) == ("refunded", 150_000 + FEE)
    get_talo_client.cache_clear()
