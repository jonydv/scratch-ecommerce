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


class Banner(TableWithId):
    """A picture of the home with its title and button. The text is never inside the picture."""

    __tablename__ = "banners"

    title: Mapped[str]
    button: Mapped[str]
    link: Mapped[str]
    alt_text: Mapped[str]
    first_day: Mapped[date | None]
    last_day: Mapped[date | None]
    position: Mapped[int]
    wide_width: Mapped[int]
    wide_height: Mapped[int]
    # Empty: phones get the wide picture.
    narrow_width: Mapped[int | None]
    narrow_height: Mapped[int | None]
