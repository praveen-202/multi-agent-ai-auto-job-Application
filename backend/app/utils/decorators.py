"""
Reusable Flask/Python decorators for the AutoJobApplication platform.
"""

from __future__ import annotations

import functools
import time
import uuid
from typing import Any, Callable

import structlog
from flask import g, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.exceptions import InsufficientPermissionsException

logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Auth / ownership decorators
# ---------------------------------------------------------------------------


def require_own_resource(user_id_param: str = "user_id") -> Callable:
    """
    Decorator that verifies the authenticated user owns the requested resource.

    The JWT identity (user_id) must match the ``user_id_param`` URL variable.
    Admin users (if ever implemented) could bypass this check by extending
    the condition.

    Usage::

        @users_bp.route("/<user_id>/profile")
        @jwt_required()
        @require_own_resource()
        def get_profile(user_id: str): ...
    """

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            verify_jwt_in_request()
            current_user_id = str(get_jwt_identity())
            resource_user_id = str(kwargs.get(user_id_param, ""))
            if current_user_id != resource_user_id:
                raise InsufficientPermissionsException(
                    "You can only access your own resources."
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


# ---------------------------------------------------------------------------
# Timing / observability decorators
# ---------------------------------------------------------------------------


def log_execution_time(fn: Callable) -> Callable:
    """
    Log the wall-clock execution time of the decorated function.

    The timing is emitted at DEBUG level via structlog.
    """

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            result = fn(*args, **kwargs)
            return result
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.debug(
                "function_executed",
                function=fn.__qualname__,
                duration_ms=round(elapsed_ms, 2),
            )

    return wrapper


# ---------------------------------------------------------------------------
# Request-ID helper
# ---------------------------------------------------------------------------


def ensure_request_id() -> str:
    """
    Return the request ID for the current request context.

    If no ID has been set yet (i.e. the logging middleware hasn't run), a new
    UUID is generated and stored in Flask's ``g`` object.
    """
    if not hasattr(g, "request_id"):
        g.request_id = str(uuid.uuid4())
    return g.request_id


# ---------------------------------------------------------------------------
# Pagination helper
# ---------------------------------------------------------------------------


def parse_pagination() -> tuple[int, int]:
    """
    Extract ``page`` and ``limit`` from the current request's query string.

    Returns:
        A ``(page, limit)`` tuple with sensible defaults (page=1, limit=20)
        and an enforced maximum limit of 100.
    """
    from app.utils.constants import PaginationDefaults

    try:
        page = max(1, int(request.args.get("page", PaginationDefaults.DEFAULT_PAGE)))
    except (TypeError, ValueError):
        page = PaginationDefaults.DEFAULT_PAGE

    try:
        limit = min(
            PaginationDefaults.MAX_LIMIT,
            max(1, int(request.args.get("limit", PaginationDefaults.DEFAULT_LIMIT))),
        )
    except (TypeError, ValueError):
        limit = PaginationDefaults.DEFAULT_LIMIT

    return page, limit
