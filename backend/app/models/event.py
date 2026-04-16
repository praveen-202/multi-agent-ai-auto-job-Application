"""
Event SQLAlchemy model.

Provides an immutable audit log of every significant action taken by a user
or agent. Events are append-only; they are never updated or deleted (except
via CASCADE when the parent user is removed).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Event(db.Model):
    """
    An immutable audit-log entry.

    ``event_data`` is stored as JSONB so that callers can attach arbitrary
    contextual information (e.g. IP address, user-agent, job URL) without
    requiring schema migrations.

    For SQLite (used in tests) JSONB falls back to JSON automatically because
    SQLAlchemy's dialect adapter handles the translation.
    """

    __tablename__ = "events"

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
    # Foreign keys
    # ------------------------------------------------------------------ #
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Event payload
    # ------------------------------------------------------------------ #
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # ------------------------------------------------------------------ #
    # Timestamp (immutable — no updated_at)
    # ------------------------------------------------------------------ #
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    # ------------------------------------------------------------------ #
    # Relationships
    # ------------------------------------------------------------------ #
    user: Mapped["User"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "User", back_populates="events"
    )
    application: Mapped["Application | None"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Application", back_populates="events"
    )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<Event id={self.id} type={self.event_type!r} "
            f"user_id={self.user_id}>"
        )

    def to_dict(self) -> dict:
        """Return a serialisable representation of the event."""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "application_id": (
                str(self.application_id) if self.application_id else None
            ),
            "event_type": self.event_type,
            "event_data": self.event_data or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
