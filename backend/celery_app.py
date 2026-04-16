"""
Celery worker entry point.

Run the worker with::

    celery -A celery_app.celery worker --loglevel=info

Or with Flower monitoring::

    celery -A celery_app.celery flower --port=5555
"""

import os

from app import celery, create_app

# Bootstrap Flask app so that tasks have access to app context
flask_app = create_app(os.environ.get("FLASK_ENV", "development"))

# Ensure all tasks are discovered
with flask_app.app_context():
    import app.agents.tasks  # noqa: F401 — registers tasks with Celery

__all__ = ["celery"]
