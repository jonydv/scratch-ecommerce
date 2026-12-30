"""Carts and delivery localities.

Revision ID: 0012
Revises: 0011
"""

from datetime import UTC, datetime
from uuid import uuid7

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012"
down_revision: str | None = "0011"

TIMESTAMP = sa.DateTime(timezone=True)

# docs/plan/06-shipping.md. The days are the proposed ones and the fees are still undefined:
# both are edited from the backoffice. Local deliveries happen on any delivery day.
NORTH, SOUTH, ANY = [1, 4], [3], [1, 3, 4]
LOCALITIES = (
    ("Cortaderas", "local", ANY),
    ("Villa Elena", "local", ANY),
    ("Los Molles", "north", NORTH),
    ("Carpintería", "north", NORTH),
    ("Cerro de Oro", "north", NORTH),
    ("Villa de Merlo", "north", NORTH),
    ("Villa Larca", "south", SOUTH),
    ("Papagayos", "south", SOUTH),
)


def upgrade() -> None:
    op.create_table(
        "carts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("token_digest", sa.String(), nullable=False),
        sa.Column("updated_at", TIMESTAMP, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_carts"),
        sa.UniqueConstraint("token_digest", name="uq_carts_token_digest"),
    )
    op.create_table(
        "cart_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("cart_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_cart_items_positive"),
        sa.ForeignKeyConstraint(
            ["cart_id"], ["carts.id"], name="fk_cart_items_cart_id_carts", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_cart_items"),
        sa.UniqueConstraint("cart_id", "variant_id", name="uq_cart_items_cart_id_variant_id"),
    )
    localities = op.create_table(
        "localities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("zone", sa.String(), nullable=False),
        sa.Column("weekdays", postgresql.JSONB(), nullable=False),
        sa.Column("fee_cents", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("fee_cents >= 0", name="ck_localities_fee_not_negative"),
        sa.PrimaryKeyConstraint("id", name="pk_localities"),
        sa.UniqueConstraint("name", name="uq_localities_name"),
    )
    now = datetime.now(UTC)
    op.bulk_insert(
        localities,
        [
            {
                "id": uuid7(),
                "created_at": now,
                "name": name,
                "zone": zone,
                "weekdays": weekdays,
                "fee_cents": None,
                "is_active": True,
                "position": position,
            }
            for position, (name, zone, weekdays) in enumerate(LOCALITIES)
        ],
    )


def downgrade() -> None:
    for table in ("localities", "cart_items", "carts"):
        op.drop_table(table)
