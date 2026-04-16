"""
UserRepository — data-access layer for the User model.

All database queries for users live here.  Services call the repository;
they never import SQLAlchemy directly.
"""

from __future__ import annotations

import uuid

import structlog

from app.models import db
from app.models.user import User

log = structlog.get_logger(__name__)


class UserRepository:
    """Encapsulates all CRUD operations on the ``users`` table."""

    # ------------------------------------------------------------------ #
    # Reads
    # ------------------------------------------------------------------ #

    def get_by_id(self, user_id: str | uuid.UUID) -> User | None:
        """Return the user with the given *user_id*, or None."""
        return db.session.get(User, str(user_id) if isinstance(user_id, str) else user_id)

    def get_by_email(self, email: str) -> User | None:
        """Return the active user with the given *email*, or None."""
        return db.session.execute(
            db.select(User).where(User.email == email.lower(), User.deleted_at.is_(None))
        ).scalar_one_or_none()

    def get_by_username(self, username: str) -> User | None:
        """Return the active user with the given *username*, or None."""
        return db.session.execute(
            db.select(User).where(
                User.username == username, User.deleted_at.is_(None)
            )
        ).scalar_one_or_none()

    def get_by_verification_token(self, token: str) -> User | None:
        """Return the user whose email-verification token matches *token*."""
        return db.session.execute(
            db.select(User).where(User.email_verification_token == token)
        ).scalar_one_or_none()

    def get_by_password_reset_token(self, token: str) -> User | None:
        """Return the user whose password-reset token matches *token*."""
        return db.session.execute(
            db.select(User).where(User.password_reset_token == token)
        ).scalar_one_or_none()

    def get_by_telegram_chat_id(self, chat_id: str) -> User | None:
        """Return the user linked to the given Telegram *chat_id*."""
        return db.session.execute(
            db.select(User).where(User.telegram_chat_id == chat_id)
        ).scalar_one_or_none()

    def email_exists(self, email: str) -> bool:
        """Return True if any user (including deleted) has this email."""
        count = db.session.execute(
            db.select(db.func.count(User.id)).where(User.email == email.lower())
        ).scalar()
        return (count or 0) > 0

    def username_exists(self, username: str) -> bool:
        """Return True if any user (including deleted) has this username."""
        count = db.session.execute(
            db.select(db.func.count(User.id)).where(User.username == username)
        ).scalar()
        return (count or 0) > 0

    # ------------------------------------------------------------------ #
    # Writes
    # ------------------------------------------------------------------ #

    def create(self, **kwargs) -> User:
        """
        Persist a new User row and return it.

        Keyword arguments map directly to User model columns.
        """
        # Normalise email
        if "email" in kwargs:
            kwargs["email"] = kwargs["email"].lower().strip()

        user = User(**kwargs)
        db.session.add(user)
        db.session.flush()  # populate ``id`` without committing
        log.info("user_created", user_id=str(user.id), email=user.email)
        return user

    def save(self, user: User) -> User:
        """
        Persist changes to an existing User row.

        ``flush`` is used so callers control the commit boundary.
        """
        db.session.add(user)
        db.session.flush()
        return user

    def delete(self, user: User) -> None:
        """
        Hard-delete a User row.

        Prefer ``user.soft_delete()`` + ``save()`` over this method.
        """
        db.session.delete(user)
        db.session.flush()
        log.info("user_hard_deleted", user_id=str(user.id))
