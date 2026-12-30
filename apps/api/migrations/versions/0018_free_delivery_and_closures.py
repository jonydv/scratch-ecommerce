"""Free delivery from an amount, and days without delivery.

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"


def upgrade() -> None:
    op.add_column("localities", sa.Column("free_from_cents", sa.Integer(), nullable=True))
    op.create_table(
        "delivery_closures",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_delivery_closures"),
        sa.UniqueConstraint("day", name="uq_delivery_closures_day"),
    )


def downgrade() -> None:
    op.drop_table("delivery_closures")
    op.drop_column("localities", "free_from_cents")
