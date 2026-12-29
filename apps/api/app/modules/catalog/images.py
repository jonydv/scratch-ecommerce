"""Turns an uploaded file into the one the store serves."""

from dataclasses import dataclass
from http import HTTPStatus
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.errors import AppError, ErrorCode
from app.modules.catalog.constants import (
    IMAGE_MAX_SIDE_PIXELS,
    IMAGE_QUALITY,
    MAX_IMAGE_PIXELS,
    MAX_UPLOAD_BYTES,
)

ACCEPTED_FORMATS = ("JPEG", "PNG", "WEBP")


@dataclass(frozen=True)
class Photo:
    content: bytes
    width: int
    height: int


def _rejected() -> AppError:
    return AppError(
        ErrorCode.INVALID_IMAGE, "Not an acceptable image", HTTPStatus.UNPROCESSABLE_ENTITY
    )


def process(upload: bytes) -> Photo:
    """Re-encodes the picture, so nothing else in the file survives, location data included."""
    if len(upload) > MAX_UPLOAD_BYTES:
        raise _rejected()
    try:
        with Image.open(BytesIO(upload), formats=ACCEPTED_FORMATS) as source:
            # Read from the header: a small file can declare an enormous picture.
            if source.width * source.height > MAX_IMAGE_PIXELS:
                raise _rejected()
            picture = ImageOps.exif_transpose(source)
            transparent = picture.has_transparency_data
            picture = picture.convert("RGBA" if transparent else "RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as error:
        raise _rejected() from error
    picture.thumbnail((IMAGE_MAX_SIDE_PIXELS, IMAGE_MAX_SIDE_PIXELS))
    output = BytesIO()
    picture.save(output, "WEBP", quality=IMAGE_QUALITY)
    return Photo(content=output.getvalue(), width=picture.width, height=picture.height)
