"""
UserService — user profile and preference management.

Handles profile updates, preferences, resume management, Telegram setup,
and LinkedIn OAuth credential management.
"""

from __future__ import annotations

import json
from typing import BinaryIO

import structlog

from app.exceptions import (
    LinkedInAuthException,
    LinkedInNotConnectedException,
    ResumeNotFoundException,
    UserNotFoundException,
)
from app.models import db
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.encryption_service import EncryptionService
from app.services.resume_service import ResumeService
from app.utils.constants import EventType

log = structlog.get_logger(__name__)


class UserService:
    """
    Provides profile and preference operations for authenticated users.

    All write methods commit the SQLAlchemy session after successful
    operations.
    """

    def __init__(
        self,
        user_repo: UserRepository,
        event_repo: EventRepository,
        encryption_service: EncryptionService,
        resume_service: ResumeService,
    ) -> None:
        self._user_repo = user_repo
        self._event_repo = event_repo
        self._encryption = encryption_service
        self._resume = resume_service

    # ------------------------------------------------------------------ #
    # Profile
    # ------------------------------------------------------------------ #

    def get_profile(self, user_id: str) -> User:
        """
        Return the profile for *user_id*.

        Raises:
            UserNotFoundException: If the user does not exist.
        """
        user = self._user_repo.get_by_id(user_id)
        if user is None or user.is_deleted:
            raise UserNotFoundException()
        return user

    def update_profile(self, user_id: str, data: dict) -> User:
        """
        Update mutable profile fields.

        Allowed fields: ``username``, ``email``.

        Args:
            user_id: The user to update.
            data: A dict of field names to new values.

        Returns:
            The updated :class:`User`.

        Raises:
            UserNotFoundException: If the user does not exist.
        """
        user = self.get_profile(user_id)

        allowed = {"username", "email"}
        for field, value in data.items():
            if field not in allowed:
                continue
            if field == "email":
                value = value.lower().strip()
            setattr(user, field, value)

        self._user_repo.save(user)
        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.CONFIG_UPDATED,
            event_data={"updated_fields": list(data.keys())},
        )
        db.session.commit()
        log.info("profile_updated", user_id=user_id, fields=list(data.keys()))
        return user

    # ------------------------------------------------------------------ #
    # Preferences
    # ------------------------------------------------------------------ #

    def get_preferences(self, user_id: str) -> dict:
        """
        Return the job-search preferences for *user_id*.

        Returns:
            A dict with keys ``target_job_title``, ``target_location``,
            ``years_experience``.
        """
        user = self.get_profile(user_id)
        return {
            "target_job_title": user.target_job_title,
            "target_location": user.target_location,
            "years_experience": user.years_experience,
        }

    def update_preferences(self, user_id: str, data: dict) -> User:
        """
        Update job-search preferences.

        Allowed fields: ``target_job_title``, ``target_location``,
        ``years_experience``.

        Returns:
            The updated :class:`User`.

        Raises:
            UserNotFoundException: If the user does not exist.
        """
        user = self.get_profile(user_id)

        allowed = {"target_job_title", "target_location", "years_experience"}
        for field, value in data.items():
            if field in allowed:
                setattr(user, field, value)

        self._user_repo.save(user)
        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.CONFIG_UPDATED,
            event_data={"preference_fields": list(data.keys())},
        )
        db.session.commit()
        log.info("preferences_updated", user_id=user_id)
        return user

    # ------------------------------------------------------------------ #
    # Resume
    # ------------------------------------------------------------------ #

    def upload_resume(self, user_id: str, file_obj: BinaryIO, filename: str) -> str:
        """
        Upload a resume file to S3 and store the key on the user record.

        Args:
            user_id: The owner's user ID.
            file_obj: Binary file-like object.
            filename: Original filename for extension validation.

        Returns:
            The S3 key of the uploaded file.
        """
        user = self.get_profile(user_id)
        s3_key = self._resume.upload_resume(user_id, file_obj, filename)

        user.resume_s3_key = s3_key
        self._user_repo.save(user)
        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.RESUME_UPLOADED,
            event_data={"s3_key": s3_key},
        )
        db.session.commit()
        log.info("resume_uploaded", user_id=user_id, s3_key=s3_key)
        return s3_key

    def get_resume_url(self, user_id: str) -> str:
        """
        Return a pre-signed S3 URL for the user's resume.

        Raises:
            ResumeNotFoundException: If no resume has been uploaded.
        """
        user = self.get_profile(user_id)
        if not user.resume_s3_key:
            raise ResumeNotFoundException()
        return self._resume.get_resume_url(user.resume_s3_key)

    # ------------------------------------------------------------------ #
    # Telegram
    # ------------------------------------------------------------------ #

    def setup_telegram(self, user_id: str, chat_id: str) -> bool:
        """
        Link a Telegram chat_id to the user account.

        Args:
            user_id: The user to update.
            chat_id: The Telegram chat ID sent by the user to the bot.

        Returns:
            True on success.
        """
        user = self.get_profile(user_id)
        user.telegram_chat_id = chat_id
        user.telegram_verified = True
        self._user_repo.save(user)
        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.TELEGRAM_VERIFIED,
            event_data={"chat_id": chat_id},
        )
        db.session.commit()
        log.info("telegram_linked", user_id=user_id, chat_id=chat_id)
        return True

    # ------------------------------------------------------------------ #
    # LinkedIn OAuth
    # ------------------------------------------------------------------ #

    def get_linkedin_auth(self, user_id: str) -> dict:
        """
        Return the decrypted LinkedIn OAuth state for the user.

        Returns:
            A dict with ``connected`` (bool) and ``state`` (dict | None).

        Raises:
            UserNotFoundException: If the user does not exist.
        """
        user = self.get_profile(user_id)
        if not user.linkedin_state_encrypted or not user.linkedin_state_iv:
            return {"connected": False, "state": None}

        try:
            plaintext = self._encryption.decrypt(
                user.linkedin_state_encrypted, user.linkedin_state_iv
            )
            state = json.loads(plaintext)
            return {"connected": True, "state": state}
        except Exception as exc:
            log.error("linkedin_decrypt_failed", user_id=user_id, error=str(exc))
            raise LinkedInAuthException("Could not retrieve LinkedIn credentials.") from exc

    def save_linkedin_auth(self, user_id: str, state_json: dict) -> bool:
        """
        Encrypt and persist LinkedIn OAuth state.

        Args:
            user_id: The user to update.
            state_json: A JSON-serialisable dict containing OAuth tokens/state.

        Returns:
            True on success.

        Raises:
            LinkedInAuthException: If encryption fails.
        """
        user = self.get_profile(user_id)

        try:
            plaintext = json.dumps(state_json)
            ciphertext, iv = self._encryption.encrypt(plaintext)
        except Exception as exc:
            raise LinkedInAuthException("Failed to encrypt LinkedIn state.") from exc

        user.linkedin_state_encrypted = ciphertext
        user.linkedin_state_iv = iv
        self._user_repo.save(user)
        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.LINKEDIN_AUTH_SAVED,
        )
        db.session.commit()
        log.info("linkedin_auth_saved", user_id=user_id)
        return True

    def clear_linkedin_auth(self, user_id: str) -> bool:
        """
        Remove stored LinkedIn OAuth credentials.

        Returns:
            True on success.
        """
        user = self.get_profile(user_id)
        user.linkedin_state_encrypted = None
        user.linkedin_state_iv = None
        self._user_repo.save(user)
        self._event_repo.create(
            user_id=user_id,
            event_type=EventType.LINKEDIN_AUTH_CLEARED,
        )
        db.session.commit()
        log.info("linkedin_auth_cleared", user_id=user_id)
        return True
