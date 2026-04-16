"""
Unit tests for AuthService.

These tests mock external dependencies (EmailService, Redis) so they run
quickly without any network or database access beyond SQLite.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from argon2 import PasswordHasher

from app.exceptions import (
    EmailNotVerifiedException,
    InvalidCredentialsException,
    InvalidTokenException,
    UserAlreadyExistsException,
)
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.email_service import EmailService

_ph = PasswordHasher()


@pytest.fixture()
def mock_email_service():
    svc = MagicMock(spec=EmailService)
    svc.send_verification_email.return_value = True
    svc.send_password_reset_email.return_value = True
    return svc


@pytest.fixture()
def auth_service(app, db, mock_email_service):
    with app.app_context():
        return AuthService(
            user_repo=UserRepository(),
            event_repo=EventRepository(),
            email_service=mock_email_service,
        )


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


class TestRegisterUser:
    def test_register_user_success(self, app, auth_service, db):
        """A new user should be created with email_verified=False."""
        with app.app_context():
            user = auth_service.register_user(
                email="newuser@example.com",
                username="newuser",
                password="StrongPass1!",
            )
            assert user.id is not None
            assert user.email == "newuser@example.com"
            assert user.email_verified is False
            assert user.is_active is True
            assert user.password_hash != "StrongPass1!"  # hashed

    def test_register_user_duplicate_email(self, app, auth_service, user_factory, db):
        """Registering with an existing email raises UserAlreadyExistsException."""
        with app.app_context():
            user_factory(email="taken@example.com")
            db.session.commit()

            with pytest.raises(UserAlreadyExistsException):
                auth_service.register_user(
                    email="taken@example.com",
                    username="brandnew",
                    password="StrongPass1!",
                )

    def test_register_user_duplicate_username(self, app, auth_service, user_factory, db):
        """Registering with an existing username raises UserAlreadyExistsException."""
        with app.app_context():
            user_factory(username="takenname")
            db.session.commit()

            with pytest.raises(UserAlreadyExistsException):
                auth_service.register_user(
                    email="unique@example.com",
                    username="takenname",
                    password="StrongPass1!",
                )

    def test_register_user_weak_password(self, app, auth_service, db):
        """Registering with a weak password raises ValueError."""
        with app.app_context():
            with pytest.raises(ValueError):
                auth_service.register_user(
                    email="weak@example.com",
                    username="weakpassuser",
                    password="1234",
                )

    def test_register_normalises_email(self, app, auth_service, db):
        """Emails should be stored lowercase."""
        with app.app_context():
            user = auth_service.register_user(
                email="  UPPER@EXAMPLE.COM  ",
                username="upperuser",
                password="StrongPass1!",
            )
            assert user.email == "upper@example.com"


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


class TestLogin:
    def test_login_success(self, app, auth_service, user_factory, db):
        """Correct credentials for a verified user should return two JWT strings."""
        with app.app_context():
            user_factory(
                email="login@example.com",
                username="loginuser",
                password="LoginPass1!",
                email_verified=True,
            )
            db.session.commit()

            access, refresh = auth_service.login("login@example.com", "LoginPass1!")
            assert isinstance(access, str) and len(access) > 20
            assert isinstance(refresh, str) and len(refresh) > 20

    def test_login_wrong_password(self, app, auth_service, user_factory, db):
        """Wrong password raises InvalidCredentialsException."""
        with app.app_context():
            user_factory(
                email="wrongpw@example.com",
                password="CorrectPass1!",
                email_verified=True,
            )
            db.session.commit()

            with pytest.raises(InvalidCredentialsException):
                auth_service.login("wrongpw@example.com", "WrongPass1!")

    def test_login_nonexistent_user(self, app, auth_service, db):
        """Login for unknown email raises InvalidCredentialsException."""
        with app.app_context():
            with pytest.raises(InvalidCredentialsException):
                auth_service.login("nobody@example.com", "AnyPass1!")

    def test_login_unverified_email(self, app, auth_service, user_factory, db):
        """Unverified users should receive EmailNotVerifiedException."""
        with app.app_context():
            user_factory(
                email="unverified@example.com",
                password="UnverifiedPass1!",
                email_verified=False,
            )
            db.session.commit()

            with pytest.raises(EmailNotVerifiedException):
                auth_service.login("unverified@example.com", "UnverifiedPass1!")


# ---------------------------------------------------------------------------
# Token refresh
# ---------------------------------------------------------------------------


class TestRefreshToken:
    def test_refresh_token(self, app, auth_service, user_factory, db):
        """A valid refresh token should yield a new access token string."""
        with app.app_context():
            user_factory(
                email="refresh@example.com",
                password="RefreshPass1!",
                email_verified=True,
            )
            db.session.commit()

            _, refresh = auth_service.login("refresh@example.com", "RefreshPass1!")
            new_access = auth_service.refresh_token(refresh)
            assert isinstance(new_access, str) and len(new_access) > 20

    def test_refresh_invalid_token(self, app, auth_service, db):
        """Garbage refresh token raises InvalidTokenException."""
        with app.app_context():
            with pytest.raises(InvalidTokenException):
                auth_service.refresh_token("not.a.real.token")


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


class TestLogout:
    def test_logout(self, app, auth_service, user_factory, db):
        """Logout should return True and not raise."""
        with app.app_context():
            user = user_factory(email="logout@example.com", email_verified=True)
            db.session.commit()

            result = auth_service.logout(user_id=str(user.id), jti="fake-jti")
            assert result is True
