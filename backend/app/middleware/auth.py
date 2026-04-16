"""
JWT authentication middleware and helper utilities.

flask-jwt-extended handles the heavy lifting; this module provides:
  - ``jwt_required_with_blocklist`` decorator that also checks the Redis
    token blocklist (so logged-out tokens are rejected immediately).
  - ``get_current_user_id()`` convenience function.
  - The ``token_in_blocklist_loader`` callback registered in the app factory.
"""

from __future__ import annotations

import functools
from typing import Any, Callable

import structlog
from flask import current_app
from flask_jwt_extended import (
    JWTManager,
    get_jwt,
    get_jwt_identity,
    jwt_required,
    verify_jwt_in_request,
)

log = structlog.get_logger(__name__)

jwt = JWTManager()

# ---------------------------------------------------------------------------
# Blocklist loader
# ---------------------------------------------------------------------------


def register_jwt_callbacks(jwt_manager: JWTManager) -> None:
    """
    Register the token-blocklist callback on the given JWTManager instance.

    This must be called after the Redis client is available in ``app.extensions``.
    """

    @jwt_manager.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header: dict, jwt_payload: dict) -> bool:  # noqa: ARG001
        """Return True if the token's JTI has been added to the blocklist."""
        jti = jwt_payload.get("jti")
        if not jti:
            return False
        redis_client = current_app.extensions.get("redis_client")
        if redis_client is None:
            log.warning("redis_unavailable_for_blocklist_check")
            return False
        try:
            return redis_client.get(f"blocklist:{jti}") is not None
        except Exception as exc:
            log.error("blocklist_check_failed", error=str(exc))
            return False

    @jwt_manager.revoked_token_loader
    def revoked_token_response(jwt_header: dict, jwt_payload: dict):  # noqa: ARG001
        from app.middleware.error_handler import _build_error_response
        return _build_error_response(401, "TOKEN_REVOKED", "Token has been revoked.")

    @jwt_manager.expired_token_loader
    def expired_token_response(jwt_header: dict, jwt_payload: dict):  # noqa: ARG001
        from app.middleware.error_handler import _build_error_response
        return _build_error_response(401, "TOKEN_EXPIRED", "Token has expired.")

    @jwt_manager.invalid_token_loader
    def invalid_token_response(reason: str):
        from app.middleware.error_handler import _build_error_response
        return _build_error_response(401, "INVALID_TOKEN", f"Invalid token: {reason}")

    @jwt_manager.unauthorized_loader
    def unauthorized_response(reason: str):
        from app.middleware.error_handler import _build_error_response
        return _build_error_response(401, "UNAUTHORIZED", "Authentication required.")


# ---------------------------------------------------------------------------
# Convenience helpers
# ---------------------------------------------------------------------------


def get_current_user_id() -> str:
    """
    Return the ``sub`` (user_id) claim from the current JWT.

    Must be called within a JWT-protected request context.
    """
    return str(get_jwt_identity())


def get_current_jti() -> str | None:
    """Return the JTI (JWT ID) of the current token, or None."""
    return get_jwt().get("jti")


# ---------------------------------------------------------------------------
# Custom decorator
# ---------------------------------------------------------------------------


def auth_required(optional: bool = False) -> Callable:
    """
    Decorator that enforces JWT authentication.

    Wraps ``flask_jwt_extended.jwt_required`` and also logs the authenticated
    user_id for observability.

    Args:
        optional: If True, missing tokens are allowed (unauthenticated access).
    """

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            verify_jwt_in_request(optional=optional)
            if not optional:
                user_id = get_jwt_identity()
                structlog.contextvars.bind_contextvars(user_id=str(user_id))
            return fn(*args, **kwargs)

        return wrapper

    return decorator
