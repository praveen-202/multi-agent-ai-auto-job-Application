"""
SQLAlchemy models package.

Importing this package exposes the shared ``db`` instance (a
``flask_sqlalchemy.SQLAlchemy`` object) plus all model classes so that
Alembic's env.py and Flask-SQLAlchemy's ``create_all`` can discover them
from a single import path::

    from app.models import db, User, Application, Event
"""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Import models AFTER db is defined so they can reference it
from app.models.user import User  # noqa: E402, F401
from app.models.application import Application  # noqa: E402, F401
from app.models.event import Event  # noqa: E402, F401
from app.models.form_answer import FormAnswer  # noqa: E402, F401

__all__ = ["db", "User", "Application", "Event", "FormAnswer"]
