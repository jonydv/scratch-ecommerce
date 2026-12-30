"""Information pages and the notice of the store."""

from datetime import date, timedelta, timezone
from http import HTTPStatus
from uuid import UUID, uuid7

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core import images
from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.integrations.storage import get_storage
from app.modules.audit import service as audit
from app.modules.content.constants import (
    MAX_BANNERS,
    NARROW_MAX_BYTES,
    NARROW_MAX_SIDE_PIXELS,
    WIDE_MAX_SIDE_PIXELS,
)
from app.modules.content.enums import BannerSize, ContentAction, PageSlug
from app.modules.content.models import Banner, Notice, Page
from app.modules.content.schemas import (
    BannerIn,
    BannerOut,
    NoticeIn,
    PageIn,
    PageLinkOut,
    PageOut,
    PictureOut,
    SiteOut,
)

# Argentina keeps the same offset all year.
STORE_TIMEZONE = timezone(timedelta(hours=-3))


def _not_found() -> AppError:
    return AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)


def _page(db: Session, slug: PageSlug) -> Page:
    page = db.scalar(select(Page).where(Page.slug == slug).with_for_update())
    if page is None:
        raise _not_found()
    return page


def _out(page: Page) -> PageOut:
    return PageOut.model_validate(page, from_attributes=True)


def _notice(db: Session) -> Notice:
    return db.scalars(select(Notice).with_for_update()).one()


def _running(first_day: date | None, last_day: date | None) -> bool:
    today = utc_now().astimezone(STORE_TIMEZONE).date()
    return (first_day is None or first_day <= today) and (last_day is None or last_day >= today)


def get_site(db: Session) -> SiteOut:
    notice = db.scalars(select(Notice)).one()
    running = _running(notice.first_day, notice.last_day)
    query = select(Page).where(Page.is_published).order_by(Page.id)
    return SiteOut(
        notice=notice.text if running else "",
        notice_link=notice.link if running else "",
        pages=[PageLinkOut(slug=PageSlug(p.slug), title=p.title) for p in db.scalars(query)],
    )


def get_published_page(db: Session, slug: PageSlug) -> PageOut:
    page = db.scalar(select(Page).where(Page.slug == slug, Page.is_published))
    if page is None:
        raise _not_found()
    return _out(page)


def list_pages(db: Session, actor: Actor) -> list[PageOut]:
    require(actor, Permission.ACCESS_BACKOFFICE)
    return [_out(page) for page in db.scalars(select(Page).order_by(Page.id))]


def update_page(db: Session, actor: Actor, slug: PageSlug, data: PageIn) -> None:
    require(actor, Permission.EDIT_CONTENT)
    if data.is_published and not data.body:
        raise AppError(
            ErrorCode.PAGE_EMPTY, "An empty page cannot be published", HTTPStatus.CONFLICT
        )
    page = _page(db, slug)
    page.title, page.body, page.is_published = data.title, data.body, data.is_published
    audit.record(
        db,
        action=ContentAction.PAGE_CHANGED,
        entity_type="page",
        entity_id=page.id,
        actor_id=actor.user_id,
        after={"slug": slug, "is_published": data.is_published},
    )
    db.commit()


def get_notice(db: Session, actor: Actor) -> NoticeIn:
    require(actor, Permission.ACCESS_BACKOFFICE)
    return NoticeIn.model_validate(db.scalars(select(Notice)).one(), from_attributes=True)


def update_notice(db: Session, actor: Actor, data: NoticeIn) -> None:
    require(actor, Permission.EDIT_CONTENT)
    notice = _notice(db)
    for key, value in data.model_dump().items():
        setattr(notice, key, value)
    audit.record(
        db,
        action=ContentAction.NOTICE_CHANGED,
        entity_type="notice",
        entity_id=notice.id,
        actor_id=actor.user_id,
        after=data.model_dump(mode="json"),
    )
    db.commit()


def banner_key(banner_id: UUID, size: BannerSize) -> str:
    return f"banners/{banner_id}/{size}.webp"


def _banner_out(banner: Banner) -> BannerOut:
    narrow = None
    if banner.narrow_width and banner.narrow_height:
        narrow = PictureOut(
            key=banner_key(banner.id, BannerSize.NARROW),
            width=banner.narrow_width,
            height=banner.narrow_height,
        )
    return BannerOut(
        id=banner.id,
        title=banner.title,
        button=banner.button,
        link=banner.link,
        alt_text=banner.alt_text,
        first_day=banner.first_day,
        last_day=banner.last_day,
        wide=PictureOut(
            key=banner_key(banner.id, BannerSize.WIDE),
            width=banner.wide_width,
            height=banner.wide_height,
        ),
        narrow=narrow,
        running=_running(banner.first_day, banner.last_day),
    )


def _banners(db: Session) -> list[Banner]:
    return list(db.scalars(select(Banner).order_by(Banner.position, Banner.id)))


def running_banners(db: Session) -> list[BannerOut]:
    return [banner for banner in map(_banner_out, _banners(db)) if banner.running]


def list_banners(db: Session, actor: Actor) -> list[BannerOut]:
    require(actor, Permission.ACCESS_BACKOFFICE)
    return [_banner_out(banner) for banner in _banners(db)]


def _lock_banners(db: Session) -> None:
    """Two people adding or moving at once must not pass the limit or share a place."""
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext('banners'))"))


def _banner(db: Session, banner_id: UUID) -> Banner:
    banner = db.get(Banner, banner_id)
    if banner is None:
        raise _not_found()
    return banner


def _audit_banner(db: Session, actor: Actor, action: ContentAction, banner_id: UUID) -> None:
    audit.record(
        db, action=action, entity_type="banner", entity_id=banner_id, actor_id=actor.user_id
    )


def add_banner(
    db: Session, actor: Actor, data: BannerIn, wide: bytes, narrow: bytes | None
) -> UUID:
    require(actor, Permission.EDIT_CONTENT)
    _lock_banners(db)
    count = db.scalar(select(func.count()).select_from(Banner)) or 0
    if count >= MAX_BANNERS:
        raise AppError(ErrorCode.TOO_MANY_BANNERS, "Too many banners", HTTPStatus.CONFLICT)
    last = db.scalar(select(func.max(Banner.position))) or 0
    wide_picture = images.process(wide, max_side=WIDE_MAX_SIDE_PIXELS)
    narrow_picture = (
        images.process(narrow, max_side=NARROW_MAX_SIDE_PIXELS, max_bytes=NARROW_MAX_BYTES)
        if narrow
        else None
    )
    banner = Banner(
        id=uuid7(),
        position=last + 1,
        wide_width=wide_picture.width,
        wide_height=wide_picture.height,
        narrow_width=narrow_picture.width if narrow_picture else None,
        narrow_height=narrow_picture.height if narrow_picture else None,
        **data.model_dump(),
    )
    db.add(banner)
    _audit_banner(db, actor, ContentAction.BANNER_ADDED, banner.id)
    # Before the commit: a file without a row is harmless, a row without a file is not.
    get_storage().save(banner_key(banner.id, BannerSize.WIDE), wide_picture.content)
    if narrow_picture:
        get_storage().save(banner_key(banner.id, BannerSize.NARROW), narrow_picture.content)
    db.commit()
    return banner.id


def update_banner(db: Session, actor: Actor, banner_id: UUID, data: BannerIn) -> None:
    require(actor, Permission.EDIT_CONTENT)
    banner = _banner(db, banner_id)
    for key, value in data.model_dump().items():
        setattr(banner, key, value)
    _audit_banner(db, actor, ContentAction.BANNER_CHANGED, banner_id)
    db.commit()


def move_banner_up(db: Session, actor: Actor, banner_id: UUID) -> None:
    require(actor, Permission.EDIT_CONTENT)
    _lock_banners(db)
    banners = _banners(db)
    index = next((i for i, banner in enumerate(banners) if banner.id == banner_id), None)
    if index is None:
        raise _not_found()
    if index == 0:
        return
    banners[index - 1], banners[index] = banners[index], banners[index - 1]
    for position, banner in enumerate(banners, start=1):
        banner.position = position
    _audit_banner(db, actor, ContentAction.BANNER_CHANGED, banner_id)
    db.commit()


def remove_banner(db: Session, actor: Actor, banner_id: UUID) -> None:
    require(actor, Permission.EDIT_CONTENT)
    db.delete(_banner(db, banner_id))
    _audit_banner(db, actor, ContentAction.BANNER_REMOVED, banner_id)
    db.commit()
    for size in BannerSize:
        get_storage().delete(banner_key(banner_id, size))
