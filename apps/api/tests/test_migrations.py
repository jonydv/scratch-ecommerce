"""Alembic on its own, as a deployment runs it, sees the same tables as the models."""

import os
import subprocess
import sys
from pathlib import Path

API_DIR = Path(__file__).parents[1]


def test_alembic_alone_agrees_with_the_migrations(database_url: str) -> None:
    check = subprocess.run(
        [sys.executable, "-m", "alembic", "check"],
        cwd=API_DIR,
        env={**os.environ, "DATABASE_URL": database_url},
        capture_output=True,
        text=True,
        check=False,
    )

    assert check.returncode == 0, check.stdout + check.stderr
