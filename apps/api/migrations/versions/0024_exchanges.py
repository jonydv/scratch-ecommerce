"""Exchanges of a delivered article for another variant.

Revision ID: 0024
Revises: 0023
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0024"
down_revision: str | None = "0023"


def upgrade() -> None:
    op.create_table(
        "exchanges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("order_item_id", sa.Uuid(), nullable=False),
        sa.Column("old_variant_id", sa.Uuid(), nullable=True),
        sa.Column("new_variant_id", sa.Uuid(), nullable=False),
        sa.Column("product_name", sa.String(), nullable=False),
        sa.Column("old_option_values", postgresql.JSONB(), nullable=False),
        sa.Column("new_option_values", postgresql.JSONB(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("visit_date", sa.Date(), nullable=True),
        sa.Column("damaged", sa.Boolean(), nullable=True),
        sa.Column("inspection_note", sa.String(), nullable=False),
        sa.Column("closing_note", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_exchanges"),
    )
    op.create_index("ix_exchanges_order_id", "exchanges", ["order_id"])
    op.create_index("ix_exchanges_status", "exchanges", ["status"])
    op.create_index(
        "uq_exchanges_open_order",
        "exchanges",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('scheduled', 'handed_over')"),
    )


def downgrade() -> None:
    op.drop_table("exchanges")
