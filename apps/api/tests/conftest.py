from collections.abc import Iterator

import pytest

from app.core.settings import Settings, get_settings

TEST_TOKEN = "test-token-" + "x" * 32
TEST_ENV = {
    "APP_ENV": "local",
    "INTERNAL_API_TOKEN": TEST_TOKEN,
    "SESSION_SECRET": "test-secret-" + "x" * 32,
    "DATABASE_URL": "postgresql://unused:unused@localhost:1/unused",
    "SITE_URL": "http://localhost:3000",
    "SMTP_HOST": "localhost",
    "SMTP_PORT": "1025",
    "EMAIL_FROM": "tienda@example.com",
}


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # A developer's .env must never change the result of a test.
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name, value in TEST_ENV.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
