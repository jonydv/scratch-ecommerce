"""Turns an uploaded file into the one the store serves."""

from dataclasses import dataclass
from http import HTTPStatus
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.errors import AppError, ErrorCode

ACCEPTED_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
IMAGE_MAX_SIDE_PIXELS = 1600
IMAGE_QUALITY = 82
# Used only when a picture has to fit a size budget.
MIN_IMAGE_QUALITY = 40
QUALITY_STEP = 8


@dataclass(frozen=True)
class Photo:
    content: bytes
    width: int
    height: int


def _rejected() -> AppError:
    return AppError(
        ErrorCode.INVALID_IMAGE, "Not an acceptable image", HTTPStatus.UNPROCESSABLE_ENTITY
    )


def process(
    upload: bytes, *, max_side: int = IMAGE_MAX_SIDE_PIXELS, max_bytes: int | None = None
) -> Photo:
    """
    Re-encodes the picture, so nothing else in the file survives, location data included.
    With `max_bytes`, the quality goes down until the file fits or reaches the minimum.
    """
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
    picture.thumbnail((max_side, max_side))
    quality = IMAGE_QUALITY
    while True:
        output = BytesIO()
        picture.save(output, "WEBP", quality=quality)
        content = output.getvalue()
        if max_bytes is None or len(content) <= max_bytes or quality <= MIN_IMAGE_QUALITY:
            return Photo(content=content, width=picture.width, height=picture.height)
        quality -= QUALITY_STEP
