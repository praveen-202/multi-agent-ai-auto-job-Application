"""
Flask application factory for the AutoJobApplication platform.

Usage::

    from app import create_app
    app = create_app("development")

The ``celery`` instance is also exposed at module level so that task modules
can import it without triggering circular imports::

    from app import celery
"""

from __future__ import annotations

import os

import redis as redis_lib
import structlog
from celery import Celery
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from app.config import config_by_name
from app.models import db

log = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# Celery instance — configured in create_app()
# ---------------------------------------------------------------------------
celery = Celery(__name__)


def create_app(config_name: str = "development") -> Flask:
    """
    Create and configure a Flask application instance.

    Args:
        config_name: One of ``"development"``, ``"testing"``, ``"production"``.

    Returns:
        A fully configured :class:`Flask` application.
    """
    app = Flask(__name__)
    app.url_map.strict_slashes = False

    # ------------------------------------------------------------------ #
    # Configuration
    # ------------------------------------------------------------------ #
    config_class = config_by_name.get(config_name, config_by_name["default"])
    # config_by_name maps to class objects; instantiate them
    if isinstance(config_class, type):
        app.config.from_object(config_class())
    else:
        app.config.from_object(config_class)

    # ------------------------------------------------------------------ #
    # Logging
    # ------------------------------------------------------------------ #
    from app.middleware.logging_middleware import setup_logging
    setup_logging(app)

    # ------------------------------------------------------------------ #
    # CORS
    # ------------------------------------------------------------------ #
    CORS(
        app,
        origins=app.config.get("CORS_ORIGINS", [
            "http://localhost:3000",
            "http://192.168.88.16:3000",
        ]),
        supports_credentials=True,
    )

    # ------------------------------------------------------------------ #
    # Database
    # ------------------------------------------------------------------ #
    db.init_app(app)

    # ------------------------------------------------------------------ #
    # JWT
    # ------------------------------------------------------------------ #
    jwt = JWTManager()
    jwt.init_app(app)

    from app.middleware.auth import register_jwt_callbacks
    register_jwt_callbacks(jwt)

    # ------------------------------------------------------------------ #
    # Redis client (shared extension)
    # ------------------------------------------------------------------ #
    if not app.config.get("TESTING"):
        try:
            redis_url = app.config.get("REDIS_URL", "redis://localhost:6379/0")
            redis_client = redis_lib.from_url(redis_url, decode_responses=False)
            redis_client.ping()
            app.extensions["redis_client"] = redis_client
            log.info("redis_connected", url=redis_url)
        except Exception as exc:
            log.warning("redis_unavailable", error=str(exc))
            app.extensions["redis_client"] = None
    else:
        app.extensions["redis_client"] = None

    # ------------------------------------------------------------------ #
    # Rate limiting
    # ------------------------------------------------------------------ #
    if app.config.get("RATELIMIT_ENABLED", True):
        limiter = Limiter(
            key_func=get_remote_address,
            app=app,
            default_limits=[app.config.get("RATELIMIT_DEFAULT", "200 per day")],
            storage_uri=app.config.get("RATELIMIT_STORAGE_URL", "memory://"),
        )
        app.extensions["limiter"] = limiter

    # ------------------------------------------------------------------ #
    # Error handlers
    # ------------------------------------------------------------------ #
    from app.middleware.error_handler import register_error_handlers
    register_error_handlers(app)

    # ------------------------------------------------------------------ #
    # Blueprints / routes
    # ------------------------------------------------------------------ #
    from app.api.v1 import register_blueprints
    register_blueprints(app)

    # ------------------------------------------------------------------ #
    # Celery configuration
    # ------------------------------------------------------------------ #
    celery.conf.update(
        broker_url=app.config.get("CELERY_BROKER_URL", "redis://localhost:6379/0"),
        result_backend=app.config.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
        task_serializer=app.config.get("CELERY_TASK_SERIALIZER", "json"),
        result_serializer=app.config.get("CELERY_RESULT_SERIALIZER", "json"),
        accept_content=app.config.get("CELERY_ACCEPT_CONTENT", ["json"]),
        timezone=app.config.get("CELERY_TIMEZONE", "UTC"),
        enable_utc=app.config.get("CELERY_ENABLE_UTC", True),
        task_track_started=app.config.get("CELERY_TASK_TRACK_STARTED", True),
        task_acks_late=app.config.get("CELERY_TASK_ACKS_LATE", True),
        worker_prefetch_multiplier=app.config.get("CELERY_WORKER_PREFETCH_MULTIPLIER", 1),
        # Make tasks eager in testing
        task_always_eager=app.config.get("CELERY_TASK_ALWAYS_EAGER", False),
        task_eager_propagates=app.config.get("CELERY_TASK_EAGER_PROPAGATES", False),
    )

    log.info(
        "app_created",
        config=config_name,
        debug=app.debug,
    )
    return app
