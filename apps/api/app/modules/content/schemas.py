from datetime import date
from typing import Annotated, Self
from uuid import UUID

from fastapi import UploadFile
from pydantic import AfterValidator, BaseModel, StringConstraints, model_validator

from app.core import rich_text
from app.modules.content.enums import PageSlug

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
# Formatted text. The limit counts the tags too.
Body = Annotated[str, StringConstraints(max_length=40_000), AfterValidator(rich_text.clean)]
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


ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
AltText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class BannerIn(BaseModel):
    title: ShortText
    button: ShortText
    link: Path
    # What the picture shows, for who cannot see it.
    alt_text: AltText
    first_day: date | None = None
    last_day: date | None = None

    @model_validator(mode="after")
    def check(self) -> Self:
        if not self.link:
            raise ValueError("A banner needs a link")
        if self.first_day and self.last_day and self.last_day < self.first_day:
            raise ValueError("The last day is before the first one")
        return self


class BannerForm(BannerIn):
    """How a new banner arrives: its texts and its pictures together."""

    wide: UploadFile
    narrow: UploadFile | None = None


class PictureOut(BaseModel):
    key: str
    width: int
    height: int


class BannerOut(BaseModel):
    id: UUID
    title: str
    button: str
    link: str
    alt_text: str
    first_day: date | None
    last_day: date | None
    wide: PictureOut
    narrow: PictureOut | None
    # Whether visitors see it today.
    running: bool
