from datetime import date, datetime

from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utc_now
from app.core.database import TableWithId


class Page(TableWithId):
    __tablename__ = "pages"

    slug: Mapped[str] = mapped_column(unique=True)
    title: Mapped[str]
    body: Mapped[str]
    is_published: Mapped[bool]
    updated_at: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)


class Notice(TableWithId):
    """The one line above the store. There is a single row."""

    __tablename__ = "notices"

    text: Mapped[str]
    link: Mapped[str]
    first_day: Mapped[date | None]
    last_day: Mapped[date | None]
