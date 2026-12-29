import pytest
from pydantic import ValidationError

from app.core.settings import Settings


@pytest.mark.parametrize("name", ["APP_ENV", "INTERNAL_API_TOKEN"])
def test_missing_variable_stops_startup(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.delenv(name)
    with pytest.raises(ValidationError):
        Settings()


def test_short_internal_token_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INTERNAL_API_TOKEN", "short")
    with pytest.raises(ValidationError):
        Settings()
