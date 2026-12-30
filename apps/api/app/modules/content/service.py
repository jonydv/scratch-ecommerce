"""Information pages and the notice of the store."""

from datetime import timedelta, timezone
from http import HTTPStatus

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import utc_now
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.modules.audit import service as audit
from app.modules.content.enums import ContentAction, PageSlug
from app.modules.content.models import Notice, Page
from app.modules.content.schemas import NoticeIn, PageIn, PageLinkOut, PageOut, SiteOut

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


def get_site(db: Session) -> SiteOut:
    today = utc_now().astimezone(STORE_TIMEZONE).date()
    notice = db.scalars(select(Notice)).one()
    running = (notice.first_day is None or notice.first_day <= today) and (
        notice.last_day is None or notice.last_day >= today
    )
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
