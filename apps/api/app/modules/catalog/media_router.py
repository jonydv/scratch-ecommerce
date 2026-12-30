"""Serves the photos kept on this computer. With R2 they come straight from Cloudflare."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core.errors import AppError, ErrorCode
from app.integrations.storage import get_storage
from app.modules.catalog.service import category_image_key, image_key

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/products/{product_id}/{image_id}.webp", response_class=FileResponse)
def read_photo(product_id: UUID, image_id: UUID) -> FileResponse:
    path = get_storage().path(image_key(product_id, image_id))
    if not path.is_file():
        raise AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)
    return FileResponse(path, media_type="image/webp")


@router.get("/categories/{image_id}.webp", response_class=FileResponse)
def read_category_picture(image_id: UUID) -> FileResponse:
    path = get_storage().path(category_image_key(image_id))
    if not path.is_file():
        raise AppError(ErrorCode.NOT_FOUND, "Not found", HTTPStatus.NOT_FOUND)
    return FileResponse(path, media_type="image/webp")
