from collections.abc import Iterator

import pytest

from app.core.settings import Settings, get_settings

TEST_TOKEN = "test-token-" + "x" * 32


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # A developer's .env must never change the result of a test.
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("INTERNAL_API_TOKEN", TEST_TOKEN)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
