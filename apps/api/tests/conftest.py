from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from testcontainers.postgres import PostgresContainer

from app.core import database
from app.core.database import sqlalchemy_url
from app.core.settings import Settings, get_settings
from app.integrations.breached_passwords import get_breached_password_checker
from app.main import create_app
from app.modules.audit import service as audit
from app.modules.auth import passwords
from app.modules.notifications import service as notifications
from tests.helpers import FakeChecker, InlineQueue, Outbox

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
    "RESEND_API_KEY": "",
    "CLOUD_TASKS_QUEUE": "",
    "TASKS_CALLER_EMAIL": "",
    "API_PUBLIC_URL": "",
    "TALO_API_BASE_URL": "",
    "TALO_USER_ID": "",
    "TALO_CLIENT_ID": "",
    "TALO_CLIENT_SECRET": "",
    "STORE_NOTIFICATIONS_EMAIL": "",
}


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    # A developer's .env must never change the result of a test.
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name, value in TEST_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MEDIA_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


API_DIR = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer("postgres:18-alpine", driver=None) as container:
        url = container.get_connection_url()
        config = Config(str(API_DIR / "alembic.ini"))
        config.attributes["database_url"] = url
        command.upgrade(config, "head")
        command.check(config)  # the models and the migrations say the same
        yield url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    engine = create_engine(sqlalchemy_url(database_url))
    yield engine
    engine.dispose()


@pytest.fixture
def outbox() -> Outbox:
    return Outbox()


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch, database_url: str, engine: Engine, outbox: Outbox
) -> Iterator[TestClient]:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE audit_log DISABLE TRIGGER audit_log_append_only"))
        connection.execute(
            text(
                "TRUNCATE users, customers, sessions, auth_tokens, auth_throttles, "
                "email_messages, audit_log, outbox_events, roles, staff_challenges, identities, "
                "addresses"
            )
        )
        connection.execute(text("ALTER TABLE audit_log ENABLE TRIGGER audit_log_append_only"))
        connection.execute(
            text("ALTER TABLE order_events DISABLE TRIGGER order_events_append_only")
        )
        connection.execute(
            text(
                "TRUNCATE orders, order_items, order_events, payments, stock_reservations, "
                "delivery_attempts, return_requests, exchanges"
            )
        )
        connection.execute(text("ALTER TABLE order_events ENABLE TRIGGER order_events_append_only"))
    monkeypatch.setenv("DATABASE_URL", database_url)
    database.get_engine.cache_clear()
    database.get_session_factory.cache_clear()
    monkeypatch.setattr(audit, "get_task_queue", InlineQueue)
    monkeypatch.setattr(notifications, "get_email_sender", lambda: outbox)
    monkeypatch.setattr(passwords, "get_breached_password_checker", FakeChecker)
    get_breached_password_checker.cache_clear()
    with TestClient(create_app(), headers={"Authorization": f"Bearer {TEST_TOKEN}"}) as client:
        yield client
    database.get_engine().dispose()
    database.get_engine.cache_clear()
    database.get_session_factory.cache_clear()


@pytest.fixture
def later(monkeypatch: pytest.MonkeyPatch) -> Callable[[timedelta], None]:
    """Moves the clock of the application forward."""

    def move(delta: timedelta) -> None:
        moment = datetime.now(UTC) + delta
        for module in (
            "app.modules.auth.service",
            "app.modules.auth.throttle",
            "app.modules.auth.repository",
            "app.modules.auth.staff",
        ):
            monkeypatch.setattr(f"{module}.utc_now", lambda: moment)

    return move
