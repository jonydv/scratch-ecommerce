"""The new address of a pending email change.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"


def upgrade() -> None:
    op.add_column("auth_tokens", sa.Column("new_email", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("auth_tokens", "new_email")
