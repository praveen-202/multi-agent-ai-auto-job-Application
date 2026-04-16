"""
FormAnswer model — stores Q&A pairs from LinkedIn forms with vector embeddings
for RAG-powered auto-fill on future applications.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FormAnswer(db.Model):
    """
    Stores a question/answer pair extracted from a LinkedIn Easy Apply form.

    The embedding column (384-dim float vector) enables semantic similarity
    search via pgvector so that future forms with similar-but-not-identical
    questions can be auto-filled with a past answer.

    source:
        AUTO   — agent filled it automatically (rule-based or RAG)
        MANUAL — user provided the answer via the frontend modal
    """

    __tablename__ = "form_answers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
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
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    # AUTO = agent filled, MANUAL = user provided via modal
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="AUTO")
    # 384-dimensional vector from all-MiniLM-L6-v2
    embedding = mapped_column(Vector(384), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    def __repr__(self) -> str:
        return f"<FormAnswer user={self.user_id} source={self.source!r} q={self.question[:40]!r}>"
