"""
Global error handler registration for the Flask application.

Every exception – whether raised explicitly (AppException subclasses),
by Flask-JWT-Extended, by Flask itself (404 / 405), or by an unhandled
Python exception – is translated into the standard JSON response envelope:

.. code-block:: json

    {
        "status": "error",
        "code": "NOT_FOUND",
        "message": "...",
        "data": null,
        "meta": { "timestamp": "...", "request_id": "..." },
        "errors": []
    }
"""

from __future__ import annotations

import traceback
from datetime import datetime, timezone
from typing import Any

import structlog
from flask import Flask, g, jsonify, request
from flask_jwt_extended.exceptions import (
    InvalidHeaderError,
    JWTDecodeError,
    NoAuthorizationError,
    RevokedTokenError,
)
from marshmallow import ValidationError
from werkzeug.exceptions import (
    Forbidden,
    MethodNotAllowed,
    NotFound,
    RequestEntityTooLarge,
    TooManyRequests,
    UnprocessableEntity,
)

from app.exceptions import AppException

log = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Response builder
# ---------------------------------------------------------------------------


def _build_error_response(
    status_code: int,
    code: str,
    message: str,
    errors: list[dict] | None = None,
    data: Any = None,
) -> tuple:
    """
    Build a standardised error response tuple (body, status_code).
    """
    request_id = getattr(g, "request_id", "unknown")
    body = {
        "status": "error",
        "code": code,
        "message": message,
        "data": data,
        "meta": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
        },
        "errors": errors or [],
    }
    return jsonify(body), status_code


# ---------------------------------------------------------------------------
# Handler registration
# ---------------------------------------------------------------------------


def register_error_handlers(app: Flask) -> None:
    """Attach all global error handlers to *app*."""

    # ------------------------------------------------------------------ #
    # Domain exceptions
    # ------------------------------------------------------------------ #
    @app.errorhandler(AppException)
    def handle_app_exception(exc: AppException):
        log.warning(
            "app_exception",
            code=exc.code,
            message=exc.message,
            http_status=exc.http_status,
            **exc.extra,
        )
        return _build_error_response(
            status_code=exc.http_status,
            code=exc.code,
            message=exc.message,
        )

    # ------------------------------------------------------------------ #
    # Marshmallow validation errors
    # ------------------------------------------------------------------ #
    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        errors = []
        for field, messages in exc.messages.items():
            if isinstance(messages, list):
                for msg in messages:
                    errors.append({"field": field, "message": msg, "code": "VALIDATION_ERROR"})
            else:
                errors.append({"field": field, "message": str(messages), "code": "VALIDATION_ERROR"})
        log.info("validation_error", errors=errors)
        return _build_error_response(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            errors=errors,
        )

    # ------------------------------------------------------------------ #
    # JWT errors
    # ------------------------------------------------------------------ #
    @app.errorhandler(NoAuthorizationError)
    def handle_no_auth(exc):
        return _build_error_response(401, "UNAUTHORIZED", "Authentication required.")

    @app.errorhandler(JWTDecodeError)
    def handle_jwt_decode(exc):
        return _build_error_response(401, "INVALID_TOKEN", "Token is invalid or malformed.")

    @app.errorhandler(RevokedTokenError)
    def handle_revoked_token(exc):
        return _build_error_response(401, "TOKEN_REVOKED", "Token has been revoked.")

    @app.errorhandler(InvalidHeaderError)
    def handle_invalid_header(exc):
        return _build_error_response(401, "INVALID_AUTH_HEADER", str(exc))

    # ------------------------------------------------------------------ #
    # Werkzeug / HTTP exceptions
    # ------------------------------------------------------------------ #
    @app.errorhandler(NotFound)
    def handle_not_found(exc):
        return _build_error_response(404, "NOT_FOUND", f"The requested URL {request.path} was not found.")

    @app.errorhandler(MethodNotAllowed)
    def handle_method_not_allowed(exc):
        return _build_error_response(405, "METHOD_NOT_ALLOWED", "HTTP method not allowed on this endpoint.")

    @app.errorhandler(Forbidden)
    def handle_forbidden(exc):
        return _build_error_response(403, "FORBIDDEN", "Access denied.")

    @app.errorhandler(TooManyRequests)
    def handle_rate_limit(exc):
        return _build_error_response(429, "RATE_LIMIT_EXCEEDED", "Too many requests. Please slow down.")

    @app.errorhandler(RequestEntityTooLarge)
    def handle_too_large(exc):
        return _build_error_response(413, "FILE_TOO_LARGE", "Request payload is too large.")

    @app.errorhandler(UnprocessableEntity)
    def handle_unprocessable(exc):
        return _build_error_response(422, "UNPROCESSABLE_ENTITY", str(exc))

    # ------------------------------------------------------------------ #
    # Catch-all — unhandled exceptions
    # ------------------------------------------------------------------ #
    @app.errorhandler(Exception)
    def handle_unhandled_exception(exc: Exception):
        tb = traceback.format_exc()
        log.error(
            "unhandled_exception",
            exc_type=type(exc).__name__,
            exc_message=str(exc),
            traceback=tb,
        )
        return _build_error_response(
            500,
            "INTERNAL_ERROR",
            "An unexpected error occurred. Please try again later.",
        )
