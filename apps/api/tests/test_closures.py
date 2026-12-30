"""Days without delivery."""

from datetime import UTC, date, datetime, timedelta
from http import HTTPStatus

from fastapi.testclient import TestClient

from app.main import API_PREFIX
from app.modules.shipping.service import next_delivery
from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import get

URL = f"{API_PREFIX}/staff/delivery-closures"


def test_a_closed_day_is_skipped() -> None:
    # Monday; deliveries on Tuesdays.
    now = datetime(2026, 1, 5, 12, tzinfo=UTC)

    assert next_delivery([1], now) == date(2026, 1, 6)
    assert next_delivery([1], now, frozenset({date(2026, 1, 6)})) == date(2026, 1, 13)


def test_the_team_closes_and_reopens_a_day(admin: Staff, client: TestClient) -> None:
    before = get(client, "/store/delivery-options").json()[0]["next_date"]
    body = {"day": before, "note": "Feriado"}

    assert admin.client.post(URL, json=body, headers=admin.headers).status_code == 204
    admin.client.post(URL, json=body, headers=admin.headers)
    listed = admin.client.get(URL, headers=admin.headers).json()

    assert get(client, "/store/delivery-options").json()[0]["next_date"] > before
    assert [c["day"] for c in listed] == [before]
    admin.client.delete(f"{URL}/{listed[0]['id']}", headers=admin.headers)
    assert get(client, "/store/delivery-options").json()[0]["next_date"] == before


def test_past_days_are_not_listed(admin: Staff) -> None:
    past = str(date.today() - timedelta(days=30))
    admin.client.post(URL, json={"day": past}, headers=admin.headers)

    assert admin.client.get(URL, headers=admin.headers).json() == []


def test_only_the_team_sees_them(client: TestClient) -> None:
    assert client.get(URL).status_code == HTTPStatus.UNAUTHORIZED
