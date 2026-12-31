"""Engine, sessions and the base class of every table."""

from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from functools import lru_cache
from typing import Annotated
from uuid import UUID, uuid7

from fastapi import Depends, Request
from sqlalchemy import DateTime, Engine, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.core.clock import utc_now
from app.core.settings import get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


# A request that holds a connection needs a thread to finish. With more requests than
# connections, every thread waits for one and none is given back. So only as many requests
# as this use the database at once, and each may open a second one (the local queue does).
MAX_REQUESTS_WITH_DATABASE = 15
POOL_SIZE = 10
POOL_OVERFLOW = 2 * MAX_REQUESTS_WITH_DATABASE - POOL_SIZE


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map = {datetime: DateTime(timezone=True)}  # noqa: RUF012


class TableWithId(Base):
    __abstract__ = True

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)


def sqlalchemy_url(url: str) -> str:
    """Providers hand out postgresql:// addresses; the driver has to be named."""
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


@lru_cache
def get_engine() -> Engine:
    url = sqlalchemy_url(get_settings().database_url.get_secret_value())
    # Parameters are hidden so that an error in the logs never carries personal data.
    return create_engine(
        url,
        hide_parameters=True,
        pool_pre_ping=True,
        pool_size=POOL_SIZE,
        max_overflow=POOL_OVERFLOW,
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(get_engine(), expire_on_commit=False)


async def _database_slot(request: Request) -> AsyncIterator[None]:
    """Waiting here takes no thread."""
    async with request.app.state.database_slots:
        yield


def get_db(_: Annotated[None, Depends(_database_slot)]) -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session
