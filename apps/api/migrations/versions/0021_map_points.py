"""The optional map point of an address, copied into each order.

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"

TABLES = ("addresses", "orders")
# Half a point is no point.
COMPLETE = "(latitude IS NULL) = (longitude IS NULL)"


def upgrade() -> None:
    for table in TABLES:
        op.add_column(table, sa.Column("latitude", sa.Float(), nullable=True))
        op.add_column(table, sa.Column("longitude", sa.Float(), nullable=True))
        op.create_check_constraint(op.f(f"ck_{table}_point_complete"), table, COMPLETE)


def downgrade() -> None:
    for table in TABLES:
        op.drop_constraint(op.f(f"ck_{table}_point_complete"), table)
        op.drop_column(table, "longitude")
        op.drop_column(table, "latitude")
