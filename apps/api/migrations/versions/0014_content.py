"""Information pages and the notice of the store.

Revision ID: 0014
Revises: 0013
"""

from datetime import UTC, datetime
from uuid import uuid7

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"

TIMESTAMP = sa.DateTime(timezone=True)

# Empty and unpublished: their texts, the legal ones above all, are written by a person.
PAGES = (
    ("quienes-somos", "Quiénes somos"),
    ("envios", "Envíos"),
    ("cambios-y-devoluciones", "Cambios y devoluciones"),
    ("preguntas-frecuentes", "Preguntas frecuentes"),
    ("contacto", "Contacto"),
    ("terminos", "Términos y condiciones"),
    ("privacidad", "Privacidad"),
)


def upgrade() -> None:
    pages = op.create_table(
        "pages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("body", sa.String(), nullable=False),
        sa.Column("is_published", sa.Boolean(), nullable=False),
        sa.Column("updated_at", TIMESTAMP, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_pages"),
        sa.UniqueConstraint("slug", name="uq_pages_slug"),
    )
    notices = op.create_table(
        "notices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("link", sa.String(), nullable=False),
        sa.Column("first_day", sa.Date(), nullable=True),
        sa.Column("last_day", sa.Date(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_notices"),
    )
    now = datetime.now(UTC)
    op.bulk_insert(
        pages,
        [
            {
                "id": uuid7(),
                "created_at": now,
                "slug": slug,
                "title": title,
                "body": "",
                "is_published": False,
                "updated_at": now,
            }
            for slug, title in PAGES
        ],
    )
    op.bulk_insert(notices, [{"id": uuid7(), "created_at": now, "text": "", "link": ""}])


def downgrade() -> None:
    op.drop_table("notices")
    op.drop_table("pages")
