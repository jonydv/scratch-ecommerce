"""Information pages and the notice."""

from datetime import date, timedelta
from http import HTTPStatus

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.test_catalog import Staff
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import get


@pytest.fixture(autouse=True)
def blank(admin: Staff, engine: Engine) -> None:
    with engine.begin() as db:
        db.execute(text("UPDATE pages SET body = '', is_published = false"))
        db.execute(
            text("UPDATE notices SET text = '', link = '', first_day = NULL, last_day = NULL")
        )


def test_a_page_is_seen_only_once_published(admin: Staff, client: TestClient) -> None:
    assert get(client, "/store/pages/contacto").status_code == HTTPStatus.NOT_FOUND
    empty = {"title": "Contacto", "body": "", "is_published": True}
    assert admin.call("PUT", "/pages/contacto", empty).json()["code"] == "PAGE_EMPTY"

    admin.call("PUT", "/pages/contacto", {**empty, "body": "Escribinos."})

    assert get(client, "/store/pages/contacto").json()["body"] == "Escribinos."
    site = get(client, "/store/site").json()
    assert site["pages"] == [{"slug": "contacto", "title": "Contacto"}]


@pytest.mark.parametrize(("days", "shown"), [(1, "Envío gratis"), (-1, "")])
def test_the_notice_follows_its_dates(
    admin: Staff, client: TestClient, days: int, shown: str
) -> None:
    last = date.today() + timedelta(days=days * 3)
    admin.call("PUT", "/notice", {"text": "Envío gratis", "last_day": str(last)})

    assert get(client, "/store/site").json()["notice"] == shown


@pytest.mark.parametrize("link", ["https://example.com", "//example.com", "javascript:alert(1)"])
def test_the_notice_cannot_lead_outside_the_store(admin: Staff, link: str) -> None:
    response = admin.call("PUT", "/notice", {"text": "Hola", "link": link})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
