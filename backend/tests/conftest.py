"""
pytest fixtures shared across all test modules.

The test suite uses:
  - SQLite in-memory (via TestingConfig) — fast, no external DB required
  - A real Flask test client
  - factory_boy factories for creating test entities
  - Helper fixtures for authentication headers
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from argon2 import PasswordHasher

from app import create_app
from app.models import db as _db
from app.models.application import Application
from app.models.user import User

_ph = PasswordHasher()


# ---------------------------------------------------------------------------
# Application / client fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def app():
    """Create a Flask app configured for testing (SQLite in-memory)."""
    flask_app = create_app("testing")
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False

    with flask_app.app_context():
        _db.create_all()
        yield flask_app
        _db.drop_all()


@pytest.fixture()
def client(app):
    """Flask test client that does not follow redirects."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """
    Provide a clean database session for each test.

    Each test runs within a transaction that is rolled back after the test
    completes, so tests are fully isolated without needing to recreate tables.
    """
    with app.app_context():
        connection = _db.engine.connect()
        transaction = connection.begin()

        # Override the session to use this connection
        _db.session.configure(bind=connection)

        yield _db

        _db.session.remove()
        transaction.rollback()
        connection.close()


# ---------------------------------------------------------------------------
# User factory
# ---------------------------------------------------------------------------


@pytest.fixture()
def user_factory(db):
    """
    Return a callable factory that creates and persists User objects.

    Usage::

        def test_something(user_factory):
            user = user_factory(email="test@example.com", email_verified=True)
    """
    created_users: list[User] = []

    def _factory(
        email: str | None = None,
        username: str | None = None,
        password: str = "TestPass123!",
        email_verified: bool = True,
        is_active: bool = True,
        **kwargs,
    ) -> User:
        uid = str(uuid.uuid4())[:8]
        user = User(
            email=email or f"user_{uid}@example.com",
            username=username or f"user_{uid}",
            password_hash=_ph.hash(password),
            email_verified=email_verified,
            is_active=is_active,
            **kwargs,
        )
        db.session.add(user)
        db.session.flush()
        created_users.append(user)
        return user

    yield _factory

    # Clean up created users
    for user in created_users:
        try:
            db.session.delete(user)
        except Exception:
            pass
    db.session.flush()


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


@pytest.fixture()
def application_factory(db, user_factory):
    """
    Return a callable factory that creates and persists Application objects.

    Usage::

        def test_something(application_factory):
            app_obj = application_factory(user=some_user, status="APPROVED")
    """
    created: list[Application] = []

    def _factory(
        user: User | None = None,
        job_title: str = "Software Engineer",
        company: str = "Acme Corp",
        job_url: str | None = None,
        source: str = "LINKEDIN",
        status: str = "PENDING",
        match_score: int | None = 75,
        **kwargs,
    ) -> Application:
        if user is None:
            user = user_factory()
        uid = str(uuid.uuid4())[:8]
        app_obj = Application(
            user_id=user.id,
            job_title=job_title,
            company=company,
            job_url=job_url or f"https://linkedin.com/jobs/view/{uid}",
            source=source,
            status=status,
            match_score=match_score,
            **kwargs,
        )
        db.session.add(app_obj)
        db.session.flush()
        created.append(app_obj)
        return app_obj

    yield _factory


# ---------------------------------------------------------------------------
# Auth headers fixture
# ---------------------------------------------------------------------------


@pytest.fixture()
def auth_headers(app, user_factory):
    """
    Return a callable that creates a user and returns valid JWT auth headers.

    Usage::

        def test_protected(client, auth_headers):
            headers = auth_headers()
            resp = client.get("/api/v1/auth/me", headers=headers)
    """
    def _make_headers(user: User | None = None, **user_kwargs) -> tuple[dict, User]:
        with app.app_context():
            from flask_jwt_extended import create_access_token

            if user is None:
                user = user_factory(**user_kwargs)
                _db.session.commit()

            access_token = create_access_token(identity=str(user.id))
            headers = {"Authorization": f"Bearer {access_token}"}
            return headers, user

    return _make_headers


# ---------------------------------------------------------------------------
# Verified user fixture (convenience shortcut)
# ---------------------------------------------------------------------------


@pytest.fixture()
def verified_user(user_factory, db):
    """Create and persist a single verified, active user."""
    user = user_factory(
        email="verified@example.com",
        username="verifieduser",
        email_verified=True,
        is_active=True,
    )
    db.session.commit()
    return user
