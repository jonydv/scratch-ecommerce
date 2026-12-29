"""A trace identifier per request, shared by logs, error responses and the audit log."""

from contextvars import ContextVar
from uuid import uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send

TRACE_ID_HEADER = "x-trace-id"

_trace_id: ContextVar[str | None] = ContextVar("trace_id", default=None)


def current_trace_id() -> str | None:
    """Empty outside a request, for example in a background task."""
    return _trace_id.get()


class TraceIdMiddleware:
    """Creates the identifier here: a value sent by a caller is never reused."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        trace_id = uuid4().hex
        _trace_id.set(trace_id)
        # Also on the request: the catch-all error handler runs outside this context.
        scope.setdefault("state", {})["trace_id"] = trace_id

        async def send_with_trace_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                header = (TRACE_ID_HEADER.encode(), trace_id.encode())
                message["headers"] = [*message.get("headers", []), header]
            await send(message)

        await self.app(scope, receive, send_with_trace_id)
