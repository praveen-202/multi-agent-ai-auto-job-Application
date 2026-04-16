"""
Application SQLAlchemy model.

Represents a single job-application lifecycle entry, from initial discovery
by the Scout agent through to final outcome (APPLIED, REJECTED, etc.).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, event
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Application(db.Model):
    """
    Tracks the full lifecycle of a job application.

    Status flow::

        PENDING → APPROVED → IN_PROGRESS → APPLIED
                           ↘ FORM_REQUIRED
                ↘ REJECTED
        PENDING → SKIPPED
        IN_PROGRESS → FAILED
    """

    __tablename__ = "applications"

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
    # Foreign key
    # ------------------------------------------------------------------ #
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ------------------------------------------------------------------ #
    # Job details
    # ------------------------------------------------------------------ #
    job_title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    job_url: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(50), nullable=False)  # JobSource constant

    # ------------------------------------------------------------------ #
    # Scoring (set by Scout/Tailor agents)
    # ------------------------------------------------------------------ #
    match_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    match_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    tailored_resume_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # ------------------------------------------------------------------ #
    # Status
    # ------------------------------------------------------------------ #
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="PENDING", index=True
    )

    # ------------------------------------------------------------------ #
    # Outcome timestamps
    # ------------------------------------------------------------------ #
    applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ------------------------------------------------------------------ #
    # RAG — unanswered form questions waiting for manual input
    # ------------------------------------------------------------------ #
    pending_questions: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # ------------------------------------------------------------------ #
    # Follow-up
    # ------------------------------------------------------------------ #
    followup_email_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    followup_email_recipient: Mapped[str | None] = mapped_column(String(255), nullable=True)
    followup_sent_at: Mapped[datetime | None] = mapped_column(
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

    # ------------------------------------------------------------------ #
    # Relationships
    # ------------------------------------------------------------------ #
    user: Mapped["User"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "User", back_populates="applications"
    )
    events: Mapped[list["Event"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        "Event",
        back_populates="application",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def __repr__(self) -> str:
        return (
            f"<Application id={self.id} company={self.company!r} "
            f"status={self.status!r}>"
        )

    def to_dict(self) -> dict:
        """Return a serialisable representation of the application."""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "job_title": self.job_title,
            "company": self.company,
            "job_url": self.job_url,
            "source": self.source,
            "status": self.status,
            "match_score": self.match_score,
            "match_reason": self.match_reason,
            "tailored_resume_url": self.tailored_resume_url,
            "applied_at": self.applied_at.isoformat() if self.applied_at else None,
            "failed_at": self.failed_at.isoformat() if self.failed_at else None,
            "failure_reason": self.failure_reason,
            "pending_questions": self.pending_questions or [],
            "followup_email_sent": self.followup_email_sent,
            "followup_email_recipient": self.followup_email_recipient,
            "followup_sent_at": (
                self.followup_sent_at.isoformat() if self.followup_sent_at else None
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------------------------------------------------------------------------
# SQLAlchemy event listeners
# ---------------------------------------------------------------------------


@event.listens_for(Application, "before_update")
def _set_updated_at(mapper, connection, target: Application) -> None:  # noqa: ARG001
    """Automatically refresh ``updated_at`` before every UPDATE statement."""
    target.updated_at = _utcnow()
