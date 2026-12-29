"""Gives a staff role to a verified account. This is how the first administrator is made.

Run from apps/api: `uv run --env-file ../../.env python -m scripts.grant_role <email> <role>`.
"""

import argparse

from app.core.database import get_session_factory
from app.core.permissions import Role
from app.modules.auth import staff


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("role", type=Role, choices=list(Role))
    arguments = parser.parse_args()

    with get_session_factory()() as db:
        try:
            staff.grant_from_console(db, email=arguments.email, role=arguments.role)
        except ValueError as error:
            parser.error(str(error))
    print(f"Role {arguments.role} granted")


if __name__ == "__main__":
    main()
