"""Banners of the home.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"


def upgrade() -> None:
    op.create_table(
        "banners",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("button", sa.String(), nullable=False),
        sa.Column("link", sa.String(), nullable=False),
        sa.Column("alt_text", sa.String(), nullable=False),
        sa.Column("first_day", sa.Date(), nullable=True),
        sa.Column("last_day", sa.Date(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("wide_width", sa.Integer(), nullable=False),
        sa.Column("wide_height", sa.Integer(), nullable=False),
        sa.Column("narrow_width", sa.Integer(), nullable=True),
        sa.Column("narrow_height", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_banners"),
    )


def downgrade() -> None:
    op.drop_table("banners")
