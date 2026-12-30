from datetime import date
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.modules.content.enums import PageSlug

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20_000)]
NoticeText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]
# Only addresses of the store itself, so the notice cannot send anyone elsewhere.
Path = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^(/([^/\s]\S*)?)?$")]


class PageIn(BaseModel):
    title: Title
    body: Body = ""
    is_published: bool = False


class PageOut(PageIn):
    slug: PageSlug


class PageLinkOut(BaseModel):
    slug: PageSlug
    title: str


class NoticeIn(BaseModel):
    text: NoticeText = ""
    link: Path = ""
    first_day: date | None = None
    last_day: date | None = None


class SiteOut(BaseModel):
    """What every page of the store shows around its content."""

    notice: str
    notice_link: str
    pages: list[PageLinkOut]
