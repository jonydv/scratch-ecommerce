"""Loads three example products, to try the store with. Local development only.

Run with: `docker compose --profile app exec api python -m scripts.seed_example_catalog`.
Prices and quantities are invented.
"""

from uuid import UUID

from app.core.database import get_session_factory
from app.core.permissions import Actor, Role
from app.core.settings import AppEnv, get_settings
from app.modules.catalog import service
from app.modules.catalog.enums import ProductStatus
from app.modules.catalog.schemas import CategoryIn, OptionIn, ProductIn, VariantIn
from app.modules.inventory.enums import MovementReason

# Not a person: the changes show in the audit log with this identifier.
SEED_ACTOR = Actor(user_id=UUID(int=0), roles=frozenset({Role.ADMIN}))
MARKER = "Ejemplo"
STOCK = 10

Options = list[tuple[str, list[str]]]

PRODUCTS: tuple[tuple[str, bool, str, int, Options], ...] = (
    ("Ropa", True, "Remera de ejemplo", 1_500_000, [("Talle", ["S", "M", "L"])]),
    ("Calzado", True, "Zapatilla de ejemplo", 4_500_000, [("Talle", ["38", "39", "40"])]),
    ("Cocina", False, "Taza de ejemplo", 800_000, []),
)


def main() -> None:
    if get_settings().app_env != AppEnv.LOCAL:
        raise SystemExit("The example catalogue is only for local development")
    with get_session_factory()() as db:
        existing = {category.name for category in service.list_categories(db, SEED_ACTOR)}
        for category, needs_guide, name, price, options in PRODUCTS:
            category_name = f"{category} ({MARKER})"
            if category_name in existing:
                print(f"Already loaded: {name}")
                continue
            category_id = service.create_category(
                db,
                SEED_ACTOR,
                CategoryIn(name=category_name, requires_size_guide=needs_guide),
            )
            product_id = service.create_product(
                db,
                SEED_ACTOR,
                ProductIn(
                    name=name,
                    description="Producto de ejemplo para probar la tienda.",
                    category_id=category_id,
                    size_guide="Guía de talles de ejemplo." if needs_guide else "",
                    options=[OptionIn(name=label, values=values) for label, values in options],
                ),
            )
            for variant in service.get_product(db, SEED_ACTOR, product_id).variants:
                data = VariantIn(sku=variant.sku, price_cents=price)
                service.update_variant(db, SEED_ACTOR, product_id, variant.id, data)
                service.move_stock(
                    db,
                    SEED_ACTOR,
                    product_id,
                    variant.id,
                    quantity=STOCK,
                    reason=MovementReason.INITIAL,
                )
            service.set_status(db, SEED_ACTOR, product_id, ProductStatus.PUBLISHED)
            print(f"Loaded: {name}")


if __name__ == "__main__":
    main()
