"""The single error format of the API: code, technical message and trace_id."""

import logging
from enum import StrEnum
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class ErrorCode(StrEnum):
    INTERNAL_ERROR = "INTERNAL_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    NOT_FOUND = "NOT_FOUND"
    HTTP_ERROR = "HTTP_ERROR"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    EMAIL_NOT_VERIFIED = "EMAIL_NOT_VERIFIED"
    TOO_MANY_ATTEMPTS = "TOO_MANY_ATTEMPTS"
    INVALID_OR_EXPIRED_LINK = "INVALID_OR_EXPIRED_LINK"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    PRODUCT_INCOMPLETE = "PRODUCT_INCOMPLETE"
    INVALID_STATE = "INVALID_STATE"
    DUPLICATE_SKU = "DUPLICATE_SKU"
    INVALID_IMAGE = "INVALID_IMAGE"
    TOO_MANY_IMAGES = "TOO_MANY_IMAGES"
    STORAGE_UNAVAILABLE = "STORAGE_UNAVAILABLE"
    INSUFFICIENT_STOCK = "INSUFFICIENT_STOCK"
    CART_FULL = "CART_FULL"
    TOO_MANY_ADDRESSES = "TOO_MANY_ADDRESSES"
    PAGE_EMPTY = "PAGE_EMPTY"
    TOO_MANY_BANNERS = "TOO_MANY_BANNERS"
    CART_EMPTY = "CART_EMPTY"
    DELIVERY_UNAVAILABLE = "DELIVERY_UNAVAILABLE"
    INVALID_DELIVERY_DATE = "INVALID_DELIVERY_DATE"
    PRICE_CHANGED = "PRICE_CHANGED"
    PAYMENTS_UNAVAILABLE = "PAYMENTS_UNAVAILABLE"
    TOO_MANY_OPEN_ORDERS = "TOO_MANY_OPEN_ORDERS"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    RETURN_TOO_LATE = "RETURN_TOO_LATE"
    REFUND_UNAVAILABLE = "REFUND_UNAVAILABLE"
    REFUNDED_IN_PART = "REFUNDED_IN_PART"
    GOOGLE_SIGN_IN_FAILED = "GOOGLE_SIGN_IN_FAILED"
    STAFF_ACCOUNT_CANNOT_BE_CLOSED = "STAFF_ACCOUNT_CANNOT_BE_CLOSED"
    FORBIDDEN = "FORBIDDEN"
    INVALID_CODE = "INVALID_CODE"
    CANNOT_REMOVE_OWN_ADMIN = "CANNOT_REMOVE_OWN_ADMIN"
    PASSWORD_TOO_SHORT = "PASSWORD_TOO_SHORT"  # noqa: S105  (a code, not a password)
    PASSWORD_TOO_LONG = "PASSWORD_TOO_LONG"  # noqa: S105
    PASSWORD_BREACHED = "PASSWORD_BREACHED"  # noqa: S105


class ErrorResponse(BaseModel):
    code: ErrorCode
    message: str
    trace_id: str


class AppError(Exception):
    """An expected failure. Services raise it without knowing anything about HTTP."""

    def __init__(self, code: ErrorCode, message: str, status: HTTPStatus) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def _trace_id(request: Request) -> str:
    return str(getattr(request.state, "trace_id", ""))


def _response(request: Request, status: int, code: ErrorCode, message: str) -> JSONResponse:
    body = ErrorResponse(code=code, message=message, trace_id=_trace_id(request))
    return JSONResponse(body.model_dump(mode="json"), status_code=status)


async def _handle_app_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101
    return _response(request, exc.status, exc.code, exc.message)


async def _handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    # The submitted values are left out on purpose: they may hold passwords or personal data.
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    fields = ", ".join(".".join(str(part) for part in error["loc"]) for error in exc.errors())
    message = f"Invalid request: {fields}"
    return _response(request, HTTPStatus.UNPROCESSABLE_ENTITY, ErrorCode.VALIDATION_ERROR, message)


async def _handle_http_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, HTTPException)  # noqa: S101
    code = ErrorCode.NOT_FOUND if exc.status_code == HTTPStatus.NOT_FOUND else ErrorCode.HTTP_ERROR
    return _response(request, exc.status_code, code, HTTPStatus(exc.status_code).phrase)


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error, trace_id=%s", _trace_id(request), exc_info=exc)
    return _response(
        request,
        HTTPStatus.INTERNAL_SERVER_ERROR,
        ErrorCode.INTERNAL_ERROR,
        "Unexpected error",
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(HTTPException, _handle_http_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
