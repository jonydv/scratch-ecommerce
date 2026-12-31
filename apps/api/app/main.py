"""Application factory. Run with `uvicorn app.main:create_app --factory`."""

from typing import Any

import anyio
from fastapi import APIRouter, Depends, FastAPI

from app.core import health
from app.core.database import MAX_REQUESTS_WITH_DATABASE
from app.core.errors import ErrorResponse, register_error_handlers
from app.core.logs import configure_logging
from app.core.security import require_internal_token
from app.core.settings import AppEnv, get_settings
from app.core.tracing import TraceIdMiddleware
from app.modules.audit.internal_router import router as internal_router
from app.modules.audit.router import router as audit_router
from app.modules.auth.google_router import router as google_router
from app.modules.auth.router import router as auth_router
from app.modules.auth.staff_router import router as staff_router
from app.modules.cart.router import router as cart_router
from app.modules.catalog.media_router import router as media_router
from app.modules.catalog.router import router as catalog_router
from app.modules.catalog.store_router import router as store_router
from app.modules.content.router import router as content_router
from app.modules.customers.router import router as customers_router
from app.modules.notifications import service as notifications
from app.modules.orders import service as orders
from app.modules.orders.router import router as orders_router
from app.modules.orders.webhooks import talo_router, tasks_router
from app.modules.returns import service as returns
from app.modules.returns.router import router as returns_router
from app.modules.returns.tasks import tasks_router as returns_tasks_router
from app.modules.shipping.router import router as shipping_router

API_PREFIX = "/api/v1"

# Documents the error format in OpenAPI, so the web client gets the error codes as types.
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {"4XX": {"model": ErrorResponse}}


def create_api_router() -> APIRouter:
    """Every module router is included here, so all of them require the internal credential."""
    return APIRouter(
        prefix=API_PREFIX,
        dependencies=[Depends(require_internal_token)],
        responses=ERROR_RESPONSES,
    )


def create_module_router() -> APIRouter:
    router = create_api_router()
    router.include_router(auth_router)
    router.include_router(google_router)
    router.include_router(staff_router)
    router.include_router(audit_router)
    router.include_router(catalog_router)
    router.include_router(media_router)
    router.include_router(customers_router)
    router.include_router(store_router)
    router.include_router(cart_router)
    router.include_router(shipping_router)
    router.include_router(content_router)
    router.include_router(orders_router)
    router.include_router(returns_router)
    return router


def create_app(api_router: APIRouter | None = None) -> FastAPI:
    settings = get_settings()  # fails here if a variable is missing
    configure_logging()
    show_docs = settings.app_env == AppEnv.LOCAL
    app = FastAPI(
        title="Store API",
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.state.database_slots = anyio.Semaphore(MAX_REQUESTS_WITH_DATABASE)
    app.add_middleware(TraceIdMiddleware)
    register_error_handlers(app)
    notifications.register_handlers()
    orders.register_handlers()
    returns.register_handlers()
    app.include_router(health.router)
    # Their own credential: the caller is Google, not the web app. Those with a fixed name
    # go first, or the route of one event would take them for an event.
    app.include_router(tasks_router)
    app.include_router(returns_tasks_router)
    app.include_router(internal_router)
    # Talo sends no credential.
    app.include_router(talo_router)
    app.include_router(api_router or create_module_router())
    return app
