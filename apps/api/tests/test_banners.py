"""The banners of the home."""

from datetime import date, timedelta
from http import HTTPStatus
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, text

from app.main import API_PREFIX
from app.modules.content.constants import MAX_BANNERS, NARROW_MAX_BYTES
from tests.test_catalog import Staff, picture
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import get

URL = f"{API_PREFIX}/staff/banners"


@pytest.fixture(autouse=True)
def no_banners(admin: Staff, engine: Engine) -> None:
    with engine.begin() as db:
        db.execute(text("TRUNCATE banners"))


def add(
    admin: Staff,
    title: str = "Verano",
    narrow: bytes | None = None,
    fields: dict[str, str] | None = None,
) -> int:
    files = {"wide": ("wide.jpg", picture((2000, 800)), "image/jpeg")}
    if narrow:
        files["narrow"] = ("narrow.jpg", narrow, "image/jpeg")
    data = {
        "title": title,
        "button": "Ver",
        "link": "/productos",
        "alt_text": "Remeras de colores",
    } | (fields or {})
    return admin.client.post(URL, files=files, data=data, headers=admin.headers).status_code


def titles(client: TestClient) -> list[str]:
    return [banner["title"] for banner in get(client, "/store/banners").json()]


def test_a_banner_is_resized_served_and_removed(admin: Staff, client: TestClient) -> None:
    # Noise is the hardest picture to compress.
    noise = BytesIO()
    Image.effect_noise((1200, 1500), 90).convert("RGB").save(noise, "JPEG", quality=95)
    assert add(admin, narrow=noise.getvalue()) == HTTPStatus.CREATED

    banner = get(client, "/store/banners").json()[0]
    narrow = client.get(f"{API_PREFIX}/media/{banner['narrow']['key']}")

    assert banner["wide"]["width"] == 1600
    assert narrow.headers["content-type"] == "image/webp"
    assert len(narrow.content) <= NARROW_MAX_BYTES * 2
    admin.client.delete(f"{URL}/{banner['id']}", headers=admin.headers)
    assert titles(client) == []
    assert client.get(f"{API_PREFIX}/media/{banner['wide']['key']}").status_code == 404


def test_only_three_in_the_order_the_team_chooses(admin: Staff, client: TestClient) -> None:
    for number in range(MAX_BANNERS):
        assert add(admin, title=str(number)) == HTTPStatus.CREATED
    assert add(admin, title="one too many") == HTTPStatus.CONFLICT

    last = admin.client.get(URL, headers=admin.headers).json()[-1]
    admin.client.post(f"{URL}/{last['id']}/up", headers=admin.headers)

    assert titles(client) == ["0", "2", "1"]


def test_visitors_see_it_only_between_its_days(admin: Staff, client: TestClient) -> None:
    today = date.today()
    add(admin, title="past", fields={"last_day": str(today - timedelta(days=2))})
    add(admin, title="future", fields={"first_day": str(today + timedelta(days=2))})
    add(admin, title="now")

    assert titles(client) == ["now"]
    assert len(admin.client.get(URL, headers=admin.headers).json()) == MAX_BANNERS


@pytest.mark.parametrize(
    "fields",
    [{"link": "https://example.com"}, {"link": ""}, {"alt_text": " "}],
)
def test_what_is_refused(admin: Staff, fields: dict[str, str]) -> None:
    assert add(admin, fields=fields) == HTTPStatus.UNPROCESSABLE_ENTITY


def test_only_the_team_adds_them(client: TestClient) -> None:
    assert client.get(URL).status_code == HTTPStatus.UNAUTHORIZED
