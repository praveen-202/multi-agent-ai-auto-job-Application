"""
AuthService — authentication business logic.

Handles registration, email verification, login/logout, JWT management,
and password reset flows.  All database interactions go through the
UserRepository; all email delivery through EmailService.
"""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone

import structlog
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
from flask import current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    decode_token,
)

from app.exceptions import (
    EmailNotVerifiedException,
    InvalidCredentialsException,
    InvalidTokenException,
    TokenExpiredException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from app.models import db
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.email_service import EmailService
from app.utils.constants import EventType
from app.utils.validators import normalize_email, validate_password_strength

log = structlog.get_logger(__name__)

_ph = PasswordHasher()

# Token TTLs
_EMAIL_TOKEN_EXPIRES_HOURS = 24
_PASSWORD_RESET_EXPIRES_HOURS = 1


class AuthService:
    """
    Provides all authentication operations for the platform.

    Each method runs within the caller's SQLAlchemy session scope; commit/
    rollback must be handled by the calling route or service layer.
    """

    def __init__(
        self,
        user_repo: UserRepository,
        event_repo: EventRepository,
        email_service: EmailService,
    ) -> None:
        self._user_repo = user_repo
        self._event_repo = event_repo
        self._email_service = email_service

    # ------------------------------------------------------------------ #
    # Registration
    # ------------------------------------------------------------------ #

    def register_user(self, email: str, username: str, password: str) -> User:
        """
        Create a new user account.

        Sends a verification email after creating the account.  The account
        is inactive (``email_verified=False``) until the user clicks the link.

        Args:
            email: Valid email address.
            username: Desired username (3-100 chars, alphanumeric + _ -).
            password: Plaintext password (must pass strength validation).

        Returns:
            The newly created :class:`User`.

        Raises:
            UserAlreadyExistsException: If email or username is taken.
            ValueError: If the password does not meet strength requirements.
        """
        email = normalize_email(email)

        # Check uniqueness
        if self._user_repo.email_exists(email):
            raise UserAlreadyExistsException("A user with that email already exists.")
        if self._user_repo.username_exists(username):
            raise UserAlreadyExistsException("That username is already taken.")

        # Validate password strength
        errors = validate_password_strength(password)
        if errors:
            raise ValueError("; ".join(errors))

        password_hash = _ph.hash(password)
        verification_token = secrets.token_urlsafe(32)

        has_email_config = bool(
            current_app.config.get("GMAIL_ADDRESS") and current_app.config.get("GMAIL_APP_PASSWORD")
        )

        user = self._user_repo.create(
            email=email,
            username=username,
            password_hash=password_hash,
            email_verification_token=verification_token if has_email_config else None,
            email_verified=False if has_email_config else True,
            is_active=True,
        )

        if has_email_config:
            try:
                self._email_service.send_verification_email(
                    to_email=email,
                    username=username,
                    token=verification_token,
                )
                log.info("verification_email_sent", email=email)
            except Exception as exc:
                log.warning("verification_email_failed", email=email, error=str(exc))
        else:
            log.info("auto_verified_no_email_config", email=email)

        self._event_repo.create(
            user_id=user.id,
            event_type=EventType.REGISTER,
            event_data={"email": email, "username": username},
        )

        db.session.commit()
        log.info("user_registered", user_id=str(user.id), email=email)
        return user

    # ------------------------------------------------------------------ #
    # Email verification
    # ------------------------------------------------------------------ #

    def verify_email(self, token: str) -> bool:
        """
        Mark the user's email as verified.

        Args:
            token: The email-verification token from the link.

        Returns:
            True on success.

        Raises:
            InvalidTokenException: If the token is unknown or already used.
        """
        user = self._user_repo.get_by_verification_token(token)
        if user is None:
            raise InvalidTokenException("Email verification token is invalid or already used.")

        user.email_verified = True
        user.email_verification_token = None
        self._user_repo.save(user)

        self._event_repo.create(
            user_id=user.id,
            event_type=EventType.EMAIL_VERIFIED,
        )

        db.session.commit()
        log.info("email_verified", user_id=str(user.id))
        return True

    # ------------------------------------------------------------------ #
    # Login / logout
    # ------------------------------------------------------------------ #

    def login(self, email: str, password: str) -> tuple[str, str]:
        """
        Validate credentials and issue JWT tokens.

        Args:
            email: The user's email address.
            password: Plaintext password to verify.

        Returns:
            A tuple of ``(access_token, refresh_token)``.

        Raises:
            InvalidCredentialsException: If email or password is wrong.
            EmailNotVerifiedException: If the account is not verified.
        """
        email = normalize_email(email)
        user = self._user_repo.get_by_email(email)

        if user is None or not user.is_active:
            raise InvalidCredentialsException()

        # Verify password
        try:
            _ph.verify(user.password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            raise InvalidCredentialsException()

        if not user.email_verified:
            raise EmailNotVerifiedException()

        # Update last_login timestamp
        user.last_login = datetime.now(timezone.utc)
        self._user_repo.save(user)

        # Issue tokens — sub is the string UUID
        identity = str(user.id)
        access_token = create_access_token(identity=identity)
        refresh_token = create_refresh_token(identity=identity)

        self._event_repo.create(
            user_id=user.id,
            event_type=EventType.LOGIN,
            event_data={"email": email},
        )

        db.session.commit()
        log.info("user_logged_in", user_id=identity)
        return access_token, refresh_token

    def refresh_token(self, refresh_token_str: str) -> str:
        """
        Issue a new access token in exchange for a valid refresh token.

        Args:
            refresh_token_str: The encoded refresh JWT.

        Returns:
            A new access token string.

        Raises:
            InvalidTokenException: If the refresh token cannot be decoded.
        """
        try:
            data = decode_token(refresh_token_str)
        except Exception as exc:
            raise InvalidTokenException(f"Invalid refresh token: {exc}") from exc

        user_id = data.get("sub")
        if not user_id:
            raise InvalidTokenException("Refresh token has no subject claim.")

        user = self._user_repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise UserNotFoundException()

        access_token = create_access_token(identity=str(user.id))
        log.info("token_refreshed", user_id=user_id)
        return access_token

    def logout(self, user_id: str, jti: str | None = None) -> bool:
        """
        Invalidate the current access and/or refresh token.

        Adds the token's JTI to the Redis blocklist so that it will be
        rejected even before it naturally expires.

        Args:
            user_id: The ID of the user logging out.
            jti: The JTI (JWT ID) of the token to revoke.

        Returns:
            True.
        """
        if jti:
            redis_client = current_app.extensions.get("redis_client")
            if redis_client:
                access_expires = current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
                ttl_seconds = int(access_expires.total_seconds()) + 60
                redis_client.setex(f"blocklist:{jti}", ttl_seconds, "1")

        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.LOGOUT,
        )
        db.session.commit()
        log.info("user_logged_out", user_id=user_id)
        return True

    # ------------------------------------------------------------------ #
    # Password reset
    # ------------------------------------------------------------------ #

    def forgot_password(self, email: str) -> bool:
        """
        Generate a password-reset token and send it by email.

        Returns True regardless of whether the email exists (to prevent
        user enumeration).

        Args:
            email: The email address to send the reset link to.

        Returns:
            True always.
        """
        email = normalize_email(email)
        user = self._user_repo.get_by_email(email)

        if user is None:
            log.info("password_reset_requested_unknown_email", email=email)
            return True  # Silent success to prevent enumeration

        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(hours=_PASSWORD_RESET_EXPIRES_HOURS)

        user.password_reset_token = token
        user.password_reset_expires = expires
        self._user_repo.save(user)

        try:
            self._email_service.send_password_reset_email(
                to_email=email,
                username=user.username,
                token=token,
            )
        except Exception as exc:
            log.error("password_reset_email_failed", email=email, error=str(exc))

        db.session.commit()
        log.info("password_reset_requested", user_id=str(user.id))
        return True

    def reset_password(self, token: str, new_password: str) -> bool:
        """
        Set a new password using a password-reset token.

        Args:
            token: The password-reset token.
            new_password: The desired new password (must pass strength check).

        Returns:
            True on success.

        Raises:
            InvalidTokenException: If the token is unknown.
            TokenExpiredException: If the token has expired.
            ValueError: If the new password fails strength validation.
        """
        user = self._user_repo.get_by_password_reset_token(token)
        if user is None:
            raise InvalidTokenException("Password reset token is invalid or already used.")

        if user.password_reset_expires and user.password_reset_expires < datetime.now(
            timezone.utc
        ):
            raise TokenExpiredException("Password reset token has expired.")

        errors = validate_password_strength(new_password)
        if errors:
            raise ValueError("; ".join(errors))

        user.password_hash = _ph.hash(new_password)
        user.password_reset_token = None
        user.password_reset_expires = None
        self._user_repo.save(user)

        self._event_repo.create(
            user_id=user.id,
            event_type=EventType.PASSWORD_RESET,
        )

        db.session.commit()
        log.info("password_reset_success", user_id=str(user.id))
        return True

    # ------------------------------------------------------------------ #
    # Current user
    # ------------------------------------------------------------------ #

    def get_current_user(self, user_id: str) -> User:
        """
        Return the User object for the authenticated user.

        Args:
            user_id: The JWT identity (``sub`` claim).

        Returns:
            The :class:`User` instance.

        Raises:
            UserNotFoundException: If the user no longer exists or is inactive.
        """
        user = self._user_repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise UserNotFoundException()
        return user
