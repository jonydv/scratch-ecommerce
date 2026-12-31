"""Formatted descriptions, size guides and pages.

Revision ID: 0023
Revises: 0022
"""

import html
import re

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"

COLUMNS = (("products", "description"), ("products", "size_guide"), ("pages", "body"))


def _paragraphs(value: str) -> str:
    """Plain text as it was shown: its blank lines apart, its line breaks kept."""
    blocks = [block.strip() for block in re.split(r"\n\s*\n", value.replace("\r\n", "\n"))]
    return "".join(
        f"<p>{html.escape(block, quote=False).replace(chr(10), '<br>')}</p>"
        for block in blocks
        if block
    )


def upgrade() -> None:
    op.add_column(
        "products", sa.Column("description_text", sa.String(), nullable=False, server_default="")
    )
    op.execute(
        "UPDATE products SET description_text = btrim(regexp_replace(description, "
        "'\\s+', ' ', 'g'))"
    )
    op.alter_column("products", "description_text", server_default=None)
    connection = op.get_bind()
    for table, column in COLUMNS:
        rows = connection.execute(
            sa.text(f"SELECT id, {column} FROM {table} WHERE {column} <> ''")  # noqa: S608
        ).all()
        for row_id, value in rows:
            connection.execute(
                sa.text(f"UPDATE {table} SET {column} = :value WHERE id = :id"),  # noqa: S608
                {"value": _paragraphs(value), "id": row_id},
            )


def downgrade() -> None:
    # The format stays in the text: it cannot be told apart from what was written before.
    op.drop_column("products", "description_text")
