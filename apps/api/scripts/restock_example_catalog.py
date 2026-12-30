"""Brings the example products back to their first stock, which trying the store uses up.

Run with: `docker compose --profile app exec api python -m scripts.restock_example_catalog`.
Local development only.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.core.settings import AppEnv, get_settings
from app.modules.catalog import service
from app.modules.inventory.enums import MovementReason
from scripts.seed_example_catalog import PRODUCTS, SEED_ACTOR, STOCK


def _example_ids(db: Session) -> list[UUID]:
    names = {name for _, _, name, _, _ in PRODUCTS}
    found: list[UUID] = []
    before: UUID | None = None
    while True:
        products, more = service.list_products(db, SEED_ACTOR, before=before)
        found += [product.id for product in products if product.name in names]
        if not more:
            return found
        before = products[-1].id


def main() -> None:
    if get_settings().app_env != AppEnv.LOCAL:
        raise SystemExit("The example catalogue is only for local development")
    with get_session_factory()() as db:
        for product_id in _example_ids(db):
            product = service.get_product(db, SEED_ACTOR, product_id)
            for variant in product.variants:
                if (missing := STOCK - (variant.stock or 0)) > 0:
                    service.move_stock(
                        db,
                        SEED_ACTOR,
                        product_id,
                        variant.id,
                        quantity=missing,
                        reason=MovementReason.INITIAL,
                    )
                    print(f"{product.name} {variant.option_values}: +{missing}")


if __name__ == "__main__":
    main()
