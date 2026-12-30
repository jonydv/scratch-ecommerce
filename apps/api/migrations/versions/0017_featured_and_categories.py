"""Featured products, and the order and picture of categories.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"


def upgrade() -> None:
    op.add_column("categories", sa.Column("position", sa.Integer(), nullable=True))
    op.add_column("categories", sa.Column("image_id", sa.Uuid(), nullable=True))
    # The order they already had: by name.
    op.execute(
        "UPDATE categories SET position = ordered.n FROM "
        "(SELECT id, row_number() OVER (ORDER BY name) AS n FROM categories) AS ordered "
        "WHERE categories.id = ordered.id"
    )
    op.alter_column("categories", "position", nullable=False)
    op.add_column(
        "products",
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.alter_column("products", "is_featured", server_default=None)


def downgrade() -> None:
    op.drop_column("products", "is_featured")
    op.drop_column("categories", "image_id")
    op.drop_column("categories", "position")
