"""HTTP for pages, the notice and the banners."""

from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form
from fastapi.responses import FileResponse

from app.core.errors import AppError, ErrorCode
from app.core.images import MAX_UPLOAD_BYTES
from app.dependencies import CurrentStaff, Db
from app.integrations.storage import get_storage
from app.modules.content import service
from app.modules.content.enums import BannerSize, PageSlug
from app.modules.content.schemas import (
    BannerForm,
    BannerIn,
    BannerOut,
    NoticeIn,
    PageIn,
    PageOut,
    SiteOut,
)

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


@router.get("/store/banners")
def read_banners(db: Db) -> list[BannerOut]:
    return service.running_banners(db)


@router.get("/media/banners/{banner_id}/{size}.webp", response_class=FileResponse)
def read_banner_picture(banner_id: UUID, size: BannerSize) -> FileResponse:
    path = get_storage().path(service.banner_key(banner_id, size))
    if not path.is_file():
        raise AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)
    return FileResponse(path, media_type="image/webp")


@router.get("/staff/banners")
def list_banners(db: Db, current: CurrentStaff) -> list[BannerOut]:
    return service.list_banners(db, current.actor)


@router.post("/staff/banners", status_code=HTTPStatus.CREATED)
def add_banner(
    form: Annotated[BannerForm, Form(media_type="multipart/form-data")],
    db: Db,
    current: CurrentStaff,
) -> None:
    # One byte over the limit is enough to know that it is too big.
    wide = form.wide.file.read(MAX_UPLOAD_BYTES + 1)
    narrow = form.narrow.file.read(MAX_UPLOAD_BYTES + 1) if form.narrow else None
    data = BannerIn.model_validate(form.model_dump(exclude={"wide", "narrow"}))
    service.add_banner(db, current.actor, data, wide, narrow)


@router.put("/staff/banners/{banner_id}", status_code=HTTPStatus.NO_CONTENT)
def update_banner(banner_id: UUID, body: BannerIn, db: Db, current: CurrentStaff) -> None:
    service.update_banner(db, current.actor, banner_id, body)


@router.post("/staff/banners/{banner_id}/up", status_code=HTTPStatus.NO_CONTENT)
def move_banner_up(banner_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.move_banner_up(db, current.actor, banner_id)


@router.delete("/staff/banners/{banner_id}", status_code=HTTPStatus.NO_CONTENT)
def remove_banner(banner_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.remove_banner(db, current.actor, banner_id)
