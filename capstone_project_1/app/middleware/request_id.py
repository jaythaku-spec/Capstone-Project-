"""Bind one request ID and log the outcome of each HTTP request."""

from time import perf_counter
from uuid import uuid4

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.logging_config import SAFE_IDENTIFIER, DeviceEvent, pending_device_events


REQUEST_ID_HEADER = "X-Request-ID"
logger = structlog.get_logger("netpulse.requests")


class RequestIDMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        clear_contextvars()
        supplied = Headers(scope=scope).getlist(REQUEST_ID_HEADER)
        if len(supplied) == 1 and SAFE_IDENTIFIER.fullmatch(supplied[0]):
            request_id = supplied[0]
        else:
            request_id = uuid4().hex

        scope.setdefault("state", {})["request_id"] = request_id
        bind_contextvars(request_id=request_id)
        events: list[DeviceEvent] = []
        event_token = pending_device_events.set(events)
        started = perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
                # Function-scoped dependencies commit before FastAPI starts the response.
                if 200 <= status_code < 300:
                    for event_logger, event, device_id in events:
                        event_logger.info(event, device_id=device_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception as error:
            logger.exception("request_failed", error_type=type(error).__name__)
            raise
        finally:
            try:
                route = scope.get("route")
                logger.info(
                    "request_completed",
                    method=scope["method"],
                    path=getattr(route, "path", scope["path"]),
                    status_code=status_code,
                    duration_ms=round((perf_counter() - started) * 1000, 3),
                )
            finally:
                pending_device_events.reset(event_token)
                clear_contextvars()
