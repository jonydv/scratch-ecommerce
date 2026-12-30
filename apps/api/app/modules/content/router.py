"""HTTP for pages and the notice."""

from http import HTTPStatus

from fastapi import APIRouter

from app.dependencies import CurrentStaff, Db
from app.modules.content import service
from app.modules.content.enums import PageSlug
from app.modules.content.schemas import NoticeIn, PageIn, PageOut, SiteOut

router = APIRouter(tags=["content"])


@router.get("/store/site")
def read_site(db: Db) -> SiteOut:
    return service.get_site(db)


@router.get("/store/pages/{slug}")
def read_page(slug: PageSlug, db: Db) -> PageOut:
    return service.get_published_page(db, slug)


@router.get("/staff/pages")
def list_pages(db: Db, current: CurrentStaff) -> list[PageOut]:
    return service.list_pages(db, current.actor)


@router.put("/staff/pages/{slug}", status_code=HTTPStatus.NO_CONTENT)
def update_page(slug: PageSlug, body: PageIn, db: Db, current: CurrentStaff) -> None:
    service.update_page(db, current.actor, slug, body)


@router.get("/staff/notice")
def read_notice(db: Db, current: CurrentStaff) -> NoticeIn:
    return service.get_notice(db, current.actor)


@router.put("/staff/notice", status_code=HTTPStatus.NO_CONTENT)
def update_notice(body: NoticeIn, db: Db, current: CurrentStaff) -> None:
    service.update_notice(db, current.actor, body)
