"""
ApplicationRepository — data-access layer for the Application model.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta

import structlog
from sqlalchemy import func, or_

from app.models import db
from app.models.application import Application

log = structlog.get_logger(__name__)


class ApplicationRepository:
    """Encapsulates all CRUD operations on the ``applications`` table."""

    # ------------------------------------------------------------------ #
    # Reads
    # ------------------------------------------------------------------ #

    def get_by_id(self, application_id: str | uuid.UUID) -> Application | None:
        """Return the application with the given *application_id*, or None."""
        return db.session.get(
            Application,
            str(application_id) if isinstance(application_id, str) else application_id,
        )

    def get_by_user_and_id(
        self, user_id: str | uuid.UUID, application_id: str | uuid.UUID
    ) -> Application | None:
        """Return the application only if it belongs to *user_id*."""
        return db.session.execute(
            db.select(Application).where(
                Application.id == str(application_id),
                Application.user_id == str(user_id),
            )
        ).scalar_one_or_none()

    def get_by_job_url_and_user(
        self, user_id: str | uuid.UUID, job_url: str
    ) -> Application | None:
        """Return an existing application for the same user + job URL."""
        return db.session.execute(
            db.select(Application).where(
                Application.user_id == str(user_id),
                Application.job_url == job_url,
            )
        ).scalar_one_or_none()

    def list_for_user(
        self,
        user_id: str | uuid.UUID,
        status: str | None = None,
        source: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        limit: int = 20,
        sort_by: str = "recent",
        date_posted: str | None = None,
        experience: str | None = None,
        company: str | None = None,
        job_type: str | None = None,
        remote: str | None = None,
        easy_apply: bool | None = None,
        location: str | None = None,
        industry: str | None = None,
        job_function: str | None = None,
        min_score: int | None = None,
    ) -> tuple[list[Application], int]:
        """
        Return a paginated, filtered list of applications for *user_id*.

        Returns:
            A tuple of ``(applications, total_count)``.
        """
        query = db.select(Application).where(Application.user_id == str(user_id))

        # --- existing filters ---
        if status:
            query = query.where(Application.status == status)
        if source:
            query = query.where(Application.source == source)
        if date_from:
            query = query.where(Application.created_at >= date_from)
        if date_to:
            query = query.where(Application.created_at <= date_to)

        # --- date_posted shortcut ---
        if date_posted == "past_24h":
            cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
            query = query.where(Application.created_at >= cutoff)
        elif date_posted == "past_week":
            cutoff = datetime.now(timezone.utc) - timedelta(days=7)
            query = query.where(Application.created_at >= cutoff)

        # --- company text search ---
        if company:
            query = query.where(Application.company.ilike(f"%{company}%"))

        # --- location text search ---
        if location:
            query = query.where(Application.job_title.ilike(f"%{location}%"))

        # --- min match score ---
        if min_score is not None:
            query = query.where(
                or_(Application.match_score >= min_score, Application.match_score.is_(None))
            )

        # --- experience (stored in job_title as text match for now) ---
        if experience:
            levels = [e.strip() for e in experience.split(",") if e.strip()]
            if levels:
                query = query.where(
                    or_(*[Application.job_title.ilike(f"%{lvl}%") for lvl in levels])
                )

        # Count before pagination
        count_query = db.select(func.count()).select_from(query.subquery())
        total = db.session.execute(count_query).scalar() or 0

        # --- sorting ---
        if sort_by == "relevant":
            query = query.order_by(Application.match_score.desc().nulls_last(), Application.created_at.desc())
        else:
            query = query.order_by(Application.created_at.desc())

        # --- pagination ---
        query = query.offset((page - 1) * limit).limit(limit)
        applications = list(db.session.execute(query).scalars().all())

        return applications, total

    def get_stats_for_user(self, user_id: str | uuid.UUID) -> dict:
        """
        Return aggregated statistics for a user's applications.
        """
        status_rows = db.session.execute(
            db.select(Application.status, func.count(Application.id).label("cnt"))
            .where(Application.user_id == str(user_id))
            .group_by(Application.status)
        ).all()

        source_rows = db.session.execute(
            db.select(Application.source, func.count(Application.id).label("cnt"))
            .where(Application.user_id == str(user_id))
            .group_by(Application.source)
        ).all()

        by_status: dict = {row.status: row.cnt for row in status_rows}
        total = sum(by_status.values())
        applied = by_status.get("APPLIED", 0)
        success_rate = round((applied / total * 100), 1) if total > 0 else 0.0

        return {
            "total": total,
            "applied": applied,
            "pending": by_status.get("PENDING", 0),
            "approved": by_status.get("APPROVED", 0),
            "rejected": by_status.get("REJECTED", 0),
            "failed": by_status.get("FAILED", 0),
            "success_rate": success_rate,
            "by_source": {row.source: row.cnt for row in source_rows},
        }

    def get_timeline_for_user(
        self, user_id: str | uuid.UUID, limit: int = 50
    ) -> list[Application]:
        """Return the most recent *limit* applications ordered newest-first."""
        return list(
            db.session.execute(
                db.select(Application)
                .where(Application.user_id == str(user_id))
                .order_by(Application.updated_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )

    def count_applied_today(self, user_id: str | uuid.UUID) -> int:
        """Return the number of APPLIED applications created today for rate-limit checks."""
        from datetime import timezone
        today = datetime.now(timezone.utc).date()
        count = db.session.execute(
            db.select(func.count(Application.id)).where(
                Application.user_id == str(user_id),
                Application.status == "APPLIED",
                func.date(Application.applied_at) == today,
            )
        ).scalar()
        return count or 0

    # ------------------------------------------------------------------ #
    # Writes
    # ------------------------------------------------------------------ #

    def create(self, **kwargs) -> Application:
        """Persist a new Application and return it."""
        if "user_id" in kwargs:
            kwargs["user_id"] = str(kwargs["user_id"])
        app_obj = Application(**kwargs)
        db.session.add(app_obj)
        db.session.flush()
        log.info(
            "application_created",
            application_id=str(app_obj.id),
            user_id=str(app_obj.user_id),
        )
        return app_obj

    def save(self, application: Application) -> Application:
        """Persist changes to an existing Application."""
        db.session.add(application)
        db.session.flush()
        return application

    def bulk_create(self, applications: list[dict]) -> list[Application]:
        """Persist multiple Application objects in one flush."""
        objs = [Application(**a) for a in applications]
        db.session.add_all(objs)
        db.session.flush()
        return objs
