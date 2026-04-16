"""
Structured logging setup and per-request logging middleware.

Uses structlog to emit JSON log lines in production and coloured console
output during development.  Every HTTP request/response is recorded with:
  - request_id (UUID injected into Flask ``g``)
  - method, path, status_code
  - duration_ms
  - user_id (when authenticated)
"""

from __future__ import annotations

import time
import uuid
from typing import TYPE_CHECKING

import structlog
from flask import Flask, g, request

if TYPE_CHECKING:
    pass


def setup_logging(app: Flask) -> None:
    """
    Configure structlog and attach before/after-request hooks to the app.

    Call this once inside the application factory.
    """
    log_format = app.config.get("LOG_FORMAT", "json")
    log_level = app.config.get("LOG_LEVEL", "INFO")

    # Choose renderer based on environment
    if log_format == "console":
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            _log_level_to_int(log_level)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Attach Flask lifecycle hooks
    app.before_request(_before_request)
    app.after_request(_after_request)


# ---------------------------------------------------------------------------
# Request lifecycle hooks
# ---------------------------------------------------------------------------


def _before_request() -> None:
    """Inject a unique request_id and start a high-resolution timer."""
    g.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    g.request_start = time.perf_counter()
    # Bind context variables so all log lines within this request carry them
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=g.request_id,
        method=request.method,
        path=request.path,
    )


def _after_request(response):
    """Log the completed request with timing and status information."""
    duration_ms = 0.0
    if hasattr(g, "request_start"):
        duration_ms = round((time.perf_counter() - g.request_start) * 1000, 2)

    # Inject request_id into response headers for client-side correlation
    response.headers["X-Request-ID"] = getattr(g, "request_id", "unknown")

    log = structlog.get_logger("http")

    # Determine log level by status code
    status_code = response.status_code
    if status_code >= 500:
        log.error(
            "request_finished",
            status_code=status_code,
            duration_ms=duration_ms,
        )
    elif status_code >= 400:
        log.warning(
            "request_finished",
            status_code=status_code,
            duration_ms=duration_ms,
        )
    else:
        log.info(
            "request_finished",
            status_code=status_code,
            duration_ms=duration_ms,
        )

    return response


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _log_level_to_int(level: str) -> int:
    """Convert a string log-level name to the stdlib logging integer value."""
    import logging

    return getattr(logging, level.upper(), logging.INFO)


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Return a structlog logger bound to the given *name*.

    This is the preferred way to obtain a logger throughout the codebase::

        from app.middleware.logging_middleware import get_logger
        log = get_logger(__name__)
    """
    return structlog.get_logger(name)
