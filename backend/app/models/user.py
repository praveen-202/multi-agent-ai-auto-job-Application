"""
User SQLAlchemy model.

Maps to the ``users`` table in PostgreSQL and represents an authenticated
platform user together with their job-search preferences and external
service credentials.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, LargeBinary, String, event
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    """
    Represents a registered platform user.

    The ``linkedin_state_encrypted`` and ``linkedin_state_iv`` columns store
    the Fernet-encrypted LinkedIn OAuth state blob so that credentials are
    never kept in plaintext.
    """

    __tablename__ = "users"

    # ------------------------------------------------------------------ #
    # Primary key
    # ------------------------------------------------------------------ #
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Identity
    # ------------------------------------------------------------------ #
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    username: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # ------------------------------------------------------------------ #
    # Account status
    # ------------------------------------------------------------------ #
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_verification_token: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )

    # ------------------------------------------------------------------ #
    # Password reset
    # ------------------------------------------------------------------ #
    password_reset_token: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )
    password_reset_expires: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ------------------------------------------------------------------ #
    # Timestamps
    # ------------------------------------------------------------------ #
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
    last_login: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ------------------------------------------------------------------ #
    # Job-search preferences
    # ------------------------------------------------------------------ #
    target_job_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    target_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)
    resume_s3_key: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # ------------------------------------------------------------------ #
    # Telegram integration
    # ------------------------------------------------------------------ #
    telegram_chat_id: Mapped[str | None] = mapped_column(
        String(100), unique=True, nullable=True
    )
    telegram_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ------------------------------------------------------------------ #
    # LinkedIn OAuth (encrypted at-rest)
    # ------------------------------------------------------------------ #
    linkedin_state_encrypted: Mapped[bytes | None] = mapped_column(
        LargeBinary, nullable=True
    )
    linkedin_state_iv: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)

    # ------------------------------------------------------------------ #
    # Relationships
    # ------------------------------------------------------------------ #
    applications: Mapped[list["Application"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Application",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    events: Mapped[list["Event"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Event",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"

    @property
    def is_deleted(self) -> bool:
        """Return True if the account has been soft-deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Mark the user as deleted without removing the row."""
        self.deleted_at = _utcnow()
        self.is_active = False

    def to_dict(self) -> dict:
        """Return a safe, serialisable representation (no secrets)."""
        return {
            "id": str(self.id),
            "email": self.email,
            "username": self.username,
            "is_active": self.is_active,
            "email_verified": self.email_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "target_job_title": self.target_job_title,
            "target_location": self.target_location,
            "years_experience": self.years_experience,
            "telegram_chat_id": self.telegram_chat_id,
            "telegram_verified": self.telegram_verified,
            "has_resume": self.resume_s3_key is not None,
            "has_linkedin": self.linkedin_state_encrypted is not None,
        }


# ---------------------------------------------------------------------------
# SQLAlchemy event listeners
# ---------------------------------------------------------------------------


@event.listens_for(User, "before_update")
def _set_updated_at(mapper, connection, target: User) -> None:  # noqa: ARG001
    """Automatically refresh ``updated_at`` before every UPDATE statement."""
    target.updated_at = _utcnow()
