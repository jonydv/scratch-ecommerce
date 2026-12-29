"""A module never reads another module's tables: it calls that module's service."""

import ast
from pathlib import Path

import pytest

MODULES_DIR = Path(__file__).parents[1] / "app" / "modules"
PUBLIC = {"service", "enums", "schemas"}


def imported_names(source: str) -> list[str]:
    names = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names += [f"{node.module}.{alias.name}" for alias in node.names]
    return names


def private_imports(module: str, source: str) -> list[str]:
    found = []
    for name in imported_names(source):
        parts = name.split(".")
        if parts[:2] != ["app", "modules"] or len(parts) < 4:
            continue
        if parts[2] != module and parts[3] not in PUBLIC:
            found.append(name)
    return found


@pytest.mark.parametrize(
    "file", sorted(MODULES_DIR.rglob("*.py")), ids=lambda f: str(f.relative_to(MODULES_DIR))
)
def test_modules_only_use_the_public_parts_of_others(file: Path) -> None:
    module = file.relative_to(MODULES_DIR).parts[0]
    assert private_imports(module, file.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(
    "line",
    [
        "from app.modules.auth import repository",
        "from app.modules.auth.models import User",
        "import app.modules.auth.models",
    ],
)
def test_the_check_catches_a_violation(line: str) -> None:
    assert private_imports("orders", line)
