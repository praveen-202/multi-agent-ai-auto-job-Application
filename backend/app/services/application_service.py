"""
ApplicationService — job-application lifecycle management.
"""

from __future__ import annotations

import structlog

from app.exceptions import (
    ApplicationNotFoundException,
    ApplicationStateException,
    InsufficientPermissionsException,
)
from app.models import db
from app.repositories.application_repository import ApplicationRepository
from app.repositories.event_repository import EventRepository
from app.utils.constants import ApplicationStatus, EventType

log = structlog.get_logger(__name__)


class ApplicationService:
    """
    Manages the lifecycle of job applications for a user.
    """

    def __init__(
        self,
        app_repo: ApplicationRepository,
        event_repo: EventRepository,
    ) -> None:
        self._app_repo = app_repo
        self._event_repo = event_repo

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #

    def list_applications(
        self,
        user_id: str,
        status: str | None = None,
        source: str | None = None,
        date_from=None,
        date_to=None,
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
    ) -> tuple[list, int]:
        """Return a paginated, filtered list of applications for *user_id*."""
        return self._app_repo.list_for_user(
            user_id=user_id,
            status=status,
            source=source,
            date_from=date_from,
            date_to=date_to,
            page=page,
            limit=limit,
            sort_by=sort_by,
            date_posted=date_posted,
            experience=experience,
            company=company,
            job_type=job_type,
            remote=remote,
            easy_apply=easy_apply,
            location=location,
            industry=industry,
            job_function=job_function,
            min_score=min_score,
        )

    def get_application(self, user_id: str, app_id: str):
        """
        Return a single application that belongs to *user_id*.

        Raises:
            ApplicationNotFoundException: If not found.
            InsufficientPermissionsException: If it belongs to another user.
        """
        application = self._app_repo.get_by_id(app_id)
        if application is None:
            raise ApplicationNotFoundException()
        if str(application.user_id) != str(user_id):
            raise InsufficientPermissionsException()
        return application

    def get_stats(self, user_id: str) -> dict:
        """Return aggregated counts grouped by status."""
        return self._app_repo.get_stats_for_user(user_id)

    def get_timeline(self, user_id: str) -> list:
        """Return recent applications ordered by last update."""
        return self._app_repo.get_timeline_for_user(user_id)

    # ------------------------------------------------------------------ #
    # Status transitions
    # ------------------------------------------------------------------ #

    def approve_application(self, user_id: str, app_id: str):
        """
        Move a PENDING application to APPROVED.

        Raises:
            ApplicationNotFoundException: If not found.
            ApplicationStateException: If the current status is not PENDING.
        """
        application = self.get_application(user_id, app_id)

        if application.status != ApplicationStatus.PENDING:
            raise ApplicationStateException(
                f"Cannot approve an application in '{application.status}' status. "
                "Only PENDING applications can be approved."
            )

        application.status = ApplicationStatus.APPROVED
        self._app_repo.save(application)
        self._event_repo.create(
            user_id=user_id,
            application_id=app_id,
            event_type=EventType.JOB_APPROVED,
            event_data={"company": application.company, "job_title": application.job_title},
        )
        db.session.commit()
        log.info("application_approved", application_id=app_id, user_id=user_id)
        return application

    def reject_application(self, user_id: str, app_id: str):
        """
        Move a PENDING or APPROVED application to REJECTED.

        Raises:
            ApplicationNotFoundException: If not found.
            ApplicationStateException: If the application cannot be rejected.
        """
        application = self.get_application(user_id, app_id)

        rejectable = {ApplicationStatus.PENDING, ApplicationStatus.APPROVED}
        if application.status not in rejectable:
            raise ApplicationStateException(
                f"Cannot reject an application in '{application.status}' status."
            )

        application.status = ApplicationStatus.REJECTED
        self._app_repo.save(application)
        self._event_repo.create(
            user_id=user_id,
            application_id=app_id,
            event_type=EventType.JOB_REJECTED,
            event_data={"company": application.company, "job_title": application.job_title},
        )
        db.session.commit()
        log.info("application_rejected", application_id=app_id, user_id=user_id)
        return application
