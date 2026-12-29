"""Writes the OpenAPI contract, from which the web client generates its types.

Run from apps/api: `uv run python -m scripts.export_openapi <output file>`.
"""

import json
import os
import sys
from pathlib import Path

PLACEHOLDERS = {
    "APP_ENV": "local",
    "INTERNAL_API_TOKEN": "x" * 32,
    "SESSION_SECRET": "x" * 32,
    "DATABASE_URL": "postgresql://unused@localhost/unused",
    "SITE_URL": "http://localhost:3000",
    "SMTP_HOST": "localhost",
    "SMTP_PORT": "1025",
    "EMAIL_FROM": "tienda@example.com",
    "RESEND_API_KEY": "",
    "CLOUD_TASKS_QUEUE": "",
    "GOOGLE_CLIENT_ID": "",
    "GOOGLE_CLIENT_SECRET": "",
}


def main(output: Path) -> None:
    # The contract does not depend on any value, so no real configuration is needed.
    os.environ.update(PLACEHOLDERS)

    from app.main import create_app  # noqa: PLC0415

    contract = json.dumps(create_app().openapi(), indent=2, sort_keys=True)
    output.write_text(contract + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
