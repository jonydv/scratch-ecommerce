"""Application factory. Run with `uvicorn app.main:create_app --factory`."""

from fastapi import APIRouter, Depends, FastAPI

from app.core import health
from app.core.errors import register_error_handlers
from app.core.security import require_internal_token
from app.core.settings import AppEnv, get_settings
from app.core.tracing import TraceIdMiddleware

API_PREFIX = "/api/v1"


def create_api_router() -> APIRouter:
    """Every module router is included here, so all of them require the internal credential."""
    return APIRouter(prefix=API_PREFIX, dependencies=[Depends(require_internal_token)])


def create_app(api_router: APIRouter | None = None) -> FastAPI:
    settings = get_settings()  # fails here if a variable is missing
    show_docs = settings.app_env == AppEnv.LOCAL
    app = FastAPI(
        title="Store API",
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.add_middleware(TraceIdMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(api_router or create_api_router())
    return app
