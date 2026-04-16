"""
EventRepository — data-access layer for the Event model (audit log).
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog

from app.models import db
from app.models.event import Event

log = structlog.get_logger(__name__)


class EventRepository:
    """Encapsulates all write and query operations on the ``events`` table."""

    # ------------------------------------------------------------------ #
    # Writes
    # ------------------------------------------------------------------ #

    def create(
        self,
        user_id: str | uuid.UUID,
        event_type: str,
        event_data: dict[str, Any] | None = None,
        application_id: str | uuid.UUID | None = None,
    ) -> Event:
        """
        Append a new audit-log event.

        Args:
            user_id: The user who triggered the event.
            event_type: One of the ``EventType`` constants.
            event_data: Arbitrary JSON-serialisable context.
            application_id: Optional application the event is linked to.

        Returns:
            The newly created :class:`Event` instance.
        """
        event = Event(
            user_id=str(user_id),
            event_type=event_type,
            event_data=event_data or {},
            application_id=str(application_id) if application_id else None,
        )
        db.session.add(event)
        db.session.flush()
        log.debug(
            "event_created",
            event_id=str(event.id),
            event_type=event_type,
            user_id=str(user_id),
        )
        return event

    # ------------------------------------------------------------------ #
    # Reads
    # ------------------------------------------------------------------ #

    def list_for_user(
        self,
        user_id: str | uuid.UUID,
        event_type: str | None = None,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[Event], int]:
        """
        Return a paginated list of events for *user_id*, newest first.

        Returns:
            A tuple of ``(events, total_count)``.
        """
        from sqlalchemy import func

        query = db.select(Event).where(Event.user_id == str(user_id))
        if event_type:
            query = query.where(Event.event_type == event_type)

        count_query = db.select(func.count()).select_from(query.subquery())
        total = db.session.execute(count_query).scalar() or 0

        query = (
            query.order_by(Event.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        events = list(db.session.execute(query).scalars().all())
        return events, total

    def list_for_application(self, application_id: str | uuid.UUID) -> list[Event]:
        """Return all events linked to a specific application, oldest first."""
        return list(
            db.session.execute(
                db.select(Event)
                .where(Event.application_id == str(application_id))
                .order_by(Event.created_at.asc())
            )
            .scalars()
            .all()
        )
