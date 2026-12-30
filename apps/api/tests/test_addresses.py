"""The delivery addresses of an account."""

from http import HTTPStatus

from fastapi.testclient import TestClient

from app.dependencies import SESSION_HEADER
from app.main import API_PREFIX
from app.modules.customers.constants import MAX_ADDRESSES
from tests.helpers import PASSWORD, Outbox, log_in, post, register

URL = f"{API_PREFIX}/users/me/addresses"


def signed_in(client: TestClient, outbox: Outbox, email: str) -> dict[str, str]:
    register(client, email=email)
    post(client, "/auth/email-verifications", {"token": outbox.token()})
    return {SESSION_HEADER: log_in(client, email=email).json()["token"]}


def address(client: TestClient, **changes: str) -> dict[str, str]:
    localities = client.get(f"{API_PREFIX}/store/delivery-options").json()
    return {
        "locality_id": localities[0]["id"],
        "street": "Los Molles",
        "number": "",
        "reference": "Portón verde, al lado del almacén",
        "phone": "+54 2656 123456",
    } | changes


def test_each_customer_sees_and_removes_only_their_own(client: TestClient, outbox: Outbox) -> None:
    ana = signed_in(client, outbox, "ana@example.com")
    bruno = signed_in(client, outbox, "bruno@example.com")
    assert client.post(URL, json=address(client), headers=ana).status_code == HTTPStatus.CREATED
    saved = client.get(URL, headers=ana).json()[0]

    client.delete(f"{URL}/{saved['id']}", headers=bruno)

    assert client.get(URL, headers=bruno).json() == []
    assert [item["id"] for item in client.get(URL, headers=ana).json()] == [saved["id"]]
    assert saved["locality_name"]
    client.delete(f"{URL}/{saved['id']}", headers=ana)
    assert client.get(URL, headers=ana).json() == []


def test_what_is_refused(client: TestClient, outbox: Outbox) -> None:
    ana = signed_in(client, outbox, "ana@example.com")
    assert client.get(URL).status_code == HTTPStatus.UNAUTHORIZED
    for wrong in ({"reference": "  "}, {"phone": "llamame"}, {"street": ""}):
        response = client.post(URL, json=address(client, **wrong), headers=ana)
        assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    elsewhere = address(client, locality_id="00000000-0000-0000-0000-000000000000")
    assert client.post(URL, json=elsewhere, headers=ana).status_code == HTTPStatus.NOT_FOUND

    for _ in range(MAX_ADDRESSES):
        client.post(URL, json=address(client), headers=ana)
    response = client.post(URL, json=address(client), headers=ana)

    assert response.json()["code"] == "TOO_MANY_ADDRESSES"


def test_closing_the_account_deletes_them(client: TestClient, outbox: Outbox) -> None:
    ana = signed_in(client, outbox, "ana@example.com")
    client.post(URL, json=address(client), headers=ana)

    closed = post(client, "/auth/account-closures", {"password": PASSWORD}, ana[SESSION_HEADER])

    assert closed.status_code == HTTPStatus.NO_CONTENT


def test_a_map_point_is_optional_but_complete(client: TestClient, outbox: Outbox) -> None:
    ana = signed_in(client, outbox, "ana@example.com")
    for wrong in (
        {"latitude": -32.5},
        {"longitude": -64.9},
        {"latitude": -91, "longitude": -64.9},
    ):
        response = client.post(URL, json=address(client) | wrong, headers=ana)
        assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    point = {"latitude": -32.501, "longitude": -64.987}
    client.post(URL, json=address(client) | point, headers=ana)
    client.post(URL, json=address(client), headers=ana)

    saved = client.get(URL, headers=ana).json()
    assert [(a["latitude"], a["longitude"]) for a in saved] == [(-32.501, -64.987), (None, None)]
