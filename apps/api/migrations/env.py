"""Alembic entry point. Needs only DATABASE_URL, so a migration job needs no other secret."""

from logging.config import fileConfig
from pathlib import Path

from alembic import context
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, pool

from app.core.database import Base, sqlalchemy_url

# Imported so that their tables are registered on Base.
from app.modules.audit import models as _audit  # noqa: F401
from app.modules.auth import models as _auth  # noqa: F401
from app.modules.cart import models as _cart  # noqa: F401
from app.modules.catalog import models as _catalog  # noqa: F401
from app.modules.content import models as _content  # noqa: F401
from app.modules.customers import models as _customers  # noqa: F401
from app.modules.inventory import models as _inventory  # noqa: F401
from app.modules.notifications import models as _notifications  # noqa: F401
from app.modules.orders import models as _orders  # noqa: F401
from app.modules.payments import models as _payments  # noqa: F401
from app.modules.pricing import models as _pricing  # noqa: F401
from app.modules.returns import models as _returns  # noqa: F401
from app.modules.shipping import models as _shipping  # noqa: F401

ROOT_ENV_FILES = tuple(directory / ".env" for directory in Path(__file__).parents[3:4])


class MigrationSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV_FILES, extra="ignore")

    database_url: SecretStr


if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

url = context.config.attributes.get("database_url") or (
    MigrationSettings().database_url.get_secret_value()  # type: ignore[call-arg]
)
engine = create_engine(sqlalchemy_url(url), poolclass=pool.NullPool)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
