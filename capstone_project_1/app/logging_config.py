"""Configure NetPulse's JSON log output and sanitize its fields."""

import logging
import re
import sys
from contextvars import ContextVar
from functools import cache
from traceback import walk_tb

import structlog


SAFE_IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,64}")
SENSITIVE_FIELDS = {
    "password", "hashed_password", "token", "access_token", "refresh_token",
    "api_key", "authorization", "secret", "jwt_secret_key", "demo_admin_password",
    "demo_viewer_password",
}
DeviceEvent = tuple[structlog.stdlib.BoundLogger, str, str]
pending_device_events: ContextVar[list[DeviceEvent] | None] = ContextVar(
    "pending_device_events", default=None
)


def safe_device_id(device_id: str) -> str:
    return device_id if SAFE_IDENTIFIER.fullmatch(device_id) else "***"


def stage_device_event(
    logger: structlog.stdlib.BoundLogger, event: str, device_id: str
) -> None:
    events = pending_device_events.get()
    if events is not None:
        events.append((logger, event, safe_device_id(device_id)))


def redact_sensitive_fields(
    _, __, event_dict: structlog.types.EventDict
) -> structlog.types.EventDict:
    for field in event_dict:
        if field.casefold() in SENSITIVE_FIELDS:
            event_dict[field] = "***"
    return event_dict


def _safe_stack_frames(exc_info):
    return [
        {
            "module": frame.f_globals.get("__name__", ""),
            "function": frame.f_code.co_name,
            "line": line,
        }
        for frame, line in walk_tb(exc_info[2])
    ]


def _strip_server_query(record: logging.LogRecord) -> bool:
    if (
        record.msg == '%s - "%s %s HTTP/%s" %d'
        and isinstance(record.args, tuple)
        and len(record.args) == 5
    ):
        client, method, target, version, status = record.args
        record.args = (client, method, target.split("?", 1)[0], version, status)
    return True


def _strip_server_traceback(record: logging.LogRecord) -> bool:
    if record.msg == "Exception in ASGI application\n":
        # The request_failed event already recorded a stack without exception messages.
        record.exc_info = None
        record.exc_text = None
    return True


@cache
def configure_logging() -> None:
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
    ]
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
    )

    handler = logging.StreamHandler(sys.__stdout__)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared_processors,
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                structlog.processors.ExceptionRenderer(_safe_stack_frames),
                redact_sensitive_fields,
                structlog.processors.JSONRenderer(),
            ],
        )
    )
    logger = logging.getLogger("netpulse")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.addHandler(handler)

    logging.getLogger("uvicorn.access").addFilter(_strip_server_query)
    logging.getLogger("uvicorn.error").addFilter(_strip_server_traceback)
