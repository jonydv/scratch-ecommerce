"""Catalogue, prices and stock, against the real database."""

from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from io import BytesIO
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, text
from sqlalchemy.exc import DatabaseError

from app.core.permissions import Role
from app.dependencies import SESSION_HEADER
from app.main import API_PREFIX
from tests.helpers import EMAIL, Outbox
from tests.test_staff import account, grant, sign_in

PACKAGE = {"weight_grams": 300, "length_mm": 300, "width_mm": 200, "height_mm": 50}


def picture(size: tuple[int, int] = (20, 10), kind: str = "JPEG", **save: Any) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, "red").save(output, kind, **save)
    return output.getvalue()


class Staff:
    def __init__(self, client: TestClient, session: str) -> None:
        self.client = client
        self.headers = {SESSION_HEADER: session}

    def call(self, method: str, path: str, body: object = None) -> Any:
        url = f"{API_PREFIX}/staff{path}"
        return self.client.request(method, url, json=body, headers=self.headers)

    def category(self, name: str = "Ropa", *, size_guide: bool = False) -> str:
        body = {"name": name, "requires_size_guide": size_guide}
        return str(self.call("POST", "/categories", body).json()["id"])

    def product(self, **data: object) -> dict[str, Any]:
        created = self.call("POST", "/products", {"name": "Taza Sierra", **data}).json()
        return dict(self.read(created["id"]))

    def read(self, product_id: str) -> Any:
        return self.call("GET", f"/products/{product_id}").json()

    def variant(self, product: dict[str, Any], index: int = 0, **data: object) -> Any:
        variant = product["variants"][index]
        body = {"sku": variant["sku"], "price_cents": 150_000, **PACKAGE, **data}
        return self.call("PUT", f"/products/{product['id']}/variants/{variant['id']}", body)

    def stock(self, product: dict[str, Any], quantity: int, index: int = 0) -> Any:
        variant = product["variants"][index]
        path = f"/products/{product['id']}/variants/{variant['id']}/stock-movements"
        return self.call("POST", path, {"quantity": quantity, "reason": "initial"})

    def photo(self, product: dict[str, Any], content: bytes | None = None, color: str = "") -> Any:
        url = f"{API_PREFIX}/staff/products/{product['id']}/images"
        files = {"file": ("photo.jpg", content or picture(), "image/jpeg")}
        return self.client.post(url, files=files, data={"color": color}, headers=self.headers)

    def status(self, product: dict[str, Any], status: str) -> Any:
        return self.call("PUT", f"/products/{product['id']}/status", {"status": status})


@pytest.fixture
def admin(client: TestClient, outbox: Outbox, engine: Engine) -> Staff:
    with engine.begin() as db:
        for table in ("price_history", "stock_movements"):
            db.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER {table}_append_only"))
        db.execute(
            text(
                "TRUNCATE products, product_images, variants, categories, prices, price_history, "
                "stock_levels, stock_movements, promotions"
            )
        )
        for table in ("price_history", "stock_movements"):
            db.execute(text(f"ALTER TABLE {table} ENABLE TRIGGER {table}_append_only"))
    account(client, outbox, EMAIL)
    grant(engine, EMAIL)
    return Staff(client, sign_in(client, outbox))


def test_a_product_without_options_gets_one_variant(admin: Staff) -> None:
    product = admin.product()

    assert product["status"] == "draft"
    assert [(v["sku"], v["option_values"]) for v in product["variants"]] == [("TAZA-SIERRA", {})]


def test_options_create_one_variant_per_combination(admin: Staff) -> None:
    options = [
        {"name": "Talle", "values": ["S", "M", "L"]},
        {"name": "Color", "values": ["Negro", "Blanco"]},
    ]

    product = admin.product(name="Remera", options=options)

    assert len(product["variants"]) == 6
    assert product["variants"][0]["sku"] == "REMERA-S-NEGRO"
    assert product["variants"][0]["option_values"] == {"Talle": "S", "Color": "Negro"}


@pytest.mark.parametrize(
    "options",
    [
        [{"name": "Talle", "values": ["S", "s"]}],
        [{"name": "Talle", "values": ["S"]}, {"name": "talle", "values": ["M"]}],
        [
            {"name": "A", "values": [str(n) for n in range(30)]},
            {"name": "B", "values": list("abcd")},
        ],
    ],
    ids=["value", "option", "too-many"],
)
def test_bad_options_are_rejected(admin: Staff, options: list[object]) -> None:
    response = admin.call("POST", "/products", {"name": "X", "options": options})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_publishing_says_what_is_missing(admin: Staff) -> None:
    category = admin.category(size_guide=True)
    product = admin.product(category_id=category)

    assert product["missing"] == [
        "description",
        "size_guide",
        "price",
        "stock",
    ]
    assert admin.status(product, "published").json()["code"] == "PRODUCT_INCOMPLETE"


def test_a_complete_product_is_published_and_stays_complete(admin: Staff) -> None:
    product = admin.product(category_id=admin.category(), description="Cerámica.")
    admin.variant(product)
    admin.stock(product, 0)

    assert admin.status(product, "published").status_code == HTTPStatus.NO_CONTENT
    emptied = {"name": "Taza Sierra", "category_id": product["category_id"], "description": ""}
    refused = admin.call("PUT", f"/products/{product['id']}", emptied)

    assert refused.json()["code"] == "PRODUCT_INCOMPLETE"
    assert admin.read(product["id"])["description"] == "Cerámica."


def test_an_archived_product_goes_back_to_draft_first(admin: Staff) -> None:
    product = admin.product()
    admin.status(product, "archived")

    assert admin.status(product, "published").json()["code"] == "INVALID_STATE"


def test_stock_is_added_up_and_never_negative(admin: Staff) -> None:
    product = admin.product()

    admin.stock(product, 5)
    admin.stock(product, -2)

    assert admin.stock(product, -4).json()["code"] == "INSUFFICIENT_STOCK"
    assert admin.read(product["id"])["variants"][0]["stock"] == 3


def test_simultaneous_adjustments_are_not_lost(admin: Staff, engine: Engine) -> None:
    product = admin.product()

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: admin.stock(product, 1), range(16)))

    assert admin.read(product["id"])["variants"][0]["stock"] == 16


def test_each_price_is_kept_and_the_history_cannot_be_rewritten(
    admin: Staff, engine: Engine
) -> None:
    product = admin.product()
    for cents in (100_000, 100_000, 120_000):
        admin.variant(product, price_cents=cents)

    with engine.connect() as db:
        history = db.execute(text("SELECT amount_cents FROM price_history ORDER BY id"))
        assert history.scalars().all() == [100_000, 120_000]
    for statement in ("DELETE FROM price_history", "UPDATE stock_movements SET quantity = 9"):
        with pytest.raises(DatabaseError, match="only accepts new rows"), engine.begin() as db:
            db.execute(text(statement))


def test_two_variants_cannot_share_a_code(admin: Staff) -> None:
    product = admin.product(options=[{"name": "Talle", "values": ["S", "M"]}])

    response = admin.variant(product, 1, sku=product["variants"][0]["sku"])

    assert response.json()["code"] == "DUPLICATE_SKU"


@pytest.mark.parametrize(
    ("role", "edits", "stock"),
    [
        (Role.CATALOG_MANAGER, 204, 403),
        (Role.WAREHOUSE, 403, 204),
        (Role.STORE_MANAGER, 204, 204),
        (Role.SUPPORT, 403, 403),
    ],
)
def test_each_role_does_only_its_part(  # noqa: PLR0913, PLR0917
    admin: Staff, outbox: Outbox, engine: Engine, role: Role, edits: int, stock: int
) -> None:
    product = admin.product()
    account(admin.client, outbox, "worker@example.com")
    grant(engine, "worker@example.com", role)
    worker = Staff(admin.client, sign_in(admin.client, outbox, "worker@example.com"))

    assert worker.variant(product).status_code == edits
    assert worker.stock(product, 1).status_code == stock
    assert worker.read(product["id"])["name"] == "Taza Sierra"


def test_a_photo_is_resized_cleaned_and_served(admin: Staff) -> None:
    exif = Image.Exif()
    exif[0x010F] = "PrivateCamera"
    product = admin.product()

    created = admin.photo(product, picture((3200, 1000), exif=exif))

    assert created.status_code == HTTPStatus.CREATED
    [image] = admin.read(product["id"])["images"]
    assert (image["width"], image["height"]) == (1600, 500)
    served = admin.client.get(f"{API_PREFIX}/media/{image['key']}")
    assert served.headers["content-type"] == "image/webp"
    assert b"PrivateCamera" not in served.content


@pytest.mark.parametrize(
    "content",
    [b"<svg onload=alert(1)>", picture(kind="GIF"), picture((8000, 6000), "PNG"), b"x" * 9_000_000],
    ids=["not-an-image", "format", "too-many-pixels", "too-big"],
)
def test_unacceptable_files_are_rejected(admin: Staff, content: bytes) -> None:
    product = admin.product()

    assert admin.photo(product, content).json()["code"] == "INVALID_IMAGE"
    assert admin.read(product["id"])["images"] == []


def test_a_photo_belongs_to_a_colour_of_the_product(admin: Staff) -> None:
    product = admin.product(options=[{"name": "Color", "values": ["Negro"]}])

    assert admin.photo(product, color="Verde").status_code == HTTPStatus.NOT_FOUND
    assert admin.photo(product, color="Negro").status_code == HTTPStatus.CREATED


def test_photos_are_not_needed_to_publish(admin: Staff) -> None:
    product = admin.product(category_id=admin.category(), description="Cerámica.")
    admin.variant(product)
    admin.stock(product, 1)
    admin.photo(product)
    admin.status(product, "published")
    [photo] = admin.read(product["id"])["images"]
    [listed] = admin.call("GET", "/products").json()["items"]
    assert listed["image_key"] == photo["key"]

    removed = admin.call("DELETE", f"/products/{product['id']}/images/{photo['id']}")

    assert removed.status_code == HTTPStatus.NO_CONTENT
    assert admin.read(product["id"])["status"] == "published"
    gone = admin.client.get(f"{API_PREFIX}/media/{photo['key']}")
    assert gone.status_code == HTTPStatus.NOT_FOUND


def test_what_is_on_sale_and_running_out_is_listed(admin: Staff) -> None:
    def on_sale(name: str, stock: int) -> None:
        product = admin.product(name=name, category_id=admin.category(name), description="x")
        admin.variant(product)
        admin.stock(product, stock)
        admin.status(product, "published")

    on_sale("Sobra", 10)
    on_sale("Queda poco", 3)
    on_sale("Se vendió", 1)

    listed = admin.call("GET", "/stock-alerts").json()

    names = [item["product_name"] for item in listed]
    assert "Sobra" not in names
    assert names.index("Se vendió") < names.index("Queda poco")
