"""Staff roles, sign-in codes and the kind of each session.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"

TIMESTAMP = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column(
        "sessions", sa.Column("kind", sa.String(), nullable=False, server_default="customer")
    )
    op.create_table(
        "roles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_roles_user_id_users"),
        sa.PrimaryKeyConstraint("user_id", "role", name="pk_roles"),
    )
    op.create_table(
        "staff_challenges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("expires_at", TIMESTAMP, nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("used_at", TIMESTAMP, nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_staff_challenges_user_id_users"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_staff_challenges"),
    )
    op.create_index("ix_staff_challenges_user_id", "staff_challenges", ["user_id"])


def downgrade() -> None:
    op.drop_table("staff_challenges")
    op.drop_table("roles")
    op.drop_column("sessions", "kind")
