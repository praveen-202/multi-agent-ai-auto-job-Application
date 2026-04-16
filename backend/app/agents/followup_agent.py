"""
FollowupAgent — sends a follow-up email to the HR contact for an applied job.

The agent uses the EmailService to deliver a professional follow-up message
and updates the application record upon successful delivery.
"""

from __future__ import annotations

import structlog

from app.exceptions import ApplicationNotFoundException, UserNotFoundException
from app.models import db
from app.repositories.application_repository import ApplicationRepository
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.email_service import EmailService
from app.utils.constants import ApplicationStatus, EventType

log = structlog.get_logger(__name__)


class FollowupAgent:
    """
    Sends follow-up emails for applications that have been submitted.

    Args:
        user_repo: Repository for user lookups.
        app_repo: Repository for application lookups and updates.
        event_repo: Repository for audit-log writes.
        email_service: Transactional email sender.
    """

    def __init__(
        self,
        user_repo: UserRepository,
        app_repo: ApplicationRepository,
        event_repo: EventRepository,
        email_service: EmailService,
    ) -> None:
        self._user_repo = user_repo
        self._app_repo = app_repo
        self._event_repo = event_repo
        self._email_service = email_service

    def send_followup(self, user_id: str, application_id: str) -> bool:
        """
        Send a follow-up email for the given application.

        The follow-up is only sent if:
          - The application exists and belongs to *user_id*.
          - The application status is APPLIED.
          - A follow-up email has NOT already been sent.
          - A ``followup_email_recipient`` address is set on the application.

        Args:
            user_id: The user who owns the application.
            application_id: The application to follow up on.

        Returns:
            True if the email was sent; False if conditions were not met.

        Raises:
            ApplicationNotFoundException: If the application is not found.
            UserNotFoundException: If the user is not found.
        """
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundException()

        application = self._app_repo.get_by_user_and_id(user_id, application_id)
        if application is None:
            raise ApplicationNotFoundException()

        # Guard conditions
        if application.status != ApplicationStatus.APPLIED:
            log.info(
                "followup_skipped_wrong_status",
                application_id=application_id,
                status=application.status,
            )
            return False

        if application.followup_email_sent:
            log.info(
                "followup_skipped_already_sent",
                application_id=application_id,
            )
            return False

        if not application.followup_email_recipient:
            log.info(
                "followup_skipped_no_recipient",
                application_id=application_id,
            )
            return False

        # Send the email
        applicant_name = user.username
        self._email_service.send_followup_email(
            to_email=application.followup_email_recipient,
            applicant_name=applicant_name,
            job_title=application.job_title,
            company=application.company,
        )

        # Mark as sent
        from datetime import datetime, timezone
        application.followup_email_sent = True
        application.followup_sent_at = datetime.now(timezone.utc)
        self._app_repo.save(application)

        self._event_repo.create(
            user_id=user_id,
            application_id=application_id,
            event_type=EventType.FOLLOWUP_SENT,
            event_data={
                "recipient": application.followup_email_recipient,
                "company": application.company,
                "job_title": application.job_title,
            },
        )

        db.session.commit()
        log.info(
            "followup_sent",
            user_id=user_id,
            application_id=application_id,
            recipient=application.followup_email_recipient,
        )
        return True
