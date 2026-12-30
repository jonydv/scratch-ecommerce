"""What the team chooses for the home: featured products and the categories."""

from http import HTTPStatus

from fastapi.testclient import TestClient

from app.main import API_PREFIX
from tests.test_catalog import Staff, picture
from tests.test_catalog import admin as admin  # noqa: PLC0414  (the fixture)
from tests.test_store import get

CATEGORIES = f"{API_PREFIX}/staff/categories"


def categories(admin: Staff) -> list[dict[str, str]]:
    return list(admin.client.get(CATEGORIES, headers=admin.headers).json())


def create(admin: Staff, name: str) -> str:
    body = {"name": name}
    return str(admin.client.post(CATEGORIES, json=body, headers=admin.headers).json()["id"])


def test_categories_keep_the_order_the_team_gives(admin: Staff) -> None:
    create(admin, "Zz primera")
    last = create(admin, "Aa segunda")

    assert [c["name"] for c in categories(admin)][-2:] == ["Zz primera", "Aa segunda"]

    admin.client.post(f"{CATEGORIES}/{last}/up", headers=admin.headers)

    assert [c["name"] for c in categories(admin)][-2:] == ["Aa segunda", "Zz primera"]


def test_a_category_picture_is_served_replaced_and_removed(
    admin: Staff, client: TestClient
) -> None:
    category = create(admin, "Con foto")
    url = f"{CATEGORIES}/{category}/image"
    files = {"file": ("a.jpg", picture((900, 900)), "image/jpeg")}

    def key() -> str | None:
        return next(c for c in categories(admin) if c["id"] == category)["image_key"]

    assert admin.client.put(url, files=files, headers=admin.headers).status_code == 204
    first = key()
    assert client.get(f"{API_PREFIX}/media/{first}").status_code == HTTPStatus.OK

    admin.client.put(url, files=files, headers=admin.headers)
    assert key() != first
    assert client.get(f"{API_PREFIX}/media/{first}").status_code == HTTPStatus.NOT_FOUND

    admin.client.delete(url, headers=admin.headers)
    assert key() is None


def test_only_what_is_featured_is_asked_for(admin: Staff, client: TestClient) -> None:
    response = get(client, "/store/products?featured=true")

    assert response.status_code == HTTPStatus.OK
    assert response.json()["items"] == []


def test_a_whole_order_of_categories_is_saved_at_once(admin: Staff) -> None:
    first, second, third = (admin.category(name) for name in ("Uno", "Dos", "Tres"))

    saved = admin.call("PUT", "/categories/order", {"ids": [third, first, second]})

    assert saved.status_code == HTTPStatus.NO_CONTENT, saved.json()
    listed = [item["id"] for item in admin.call("GET", "/categories").json()]
    assert listed == [third, first, second]
    for stale in ([third, first], [third, third, first, second]):
        response = admin.call("PUT", "/categories/order", {"ids": stale})
        assert response.json()["code"] == "INVALID_STATE"
