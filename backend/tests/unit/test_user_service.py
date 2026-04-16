"""
Unit tests for UserService.

Tests profile, preference, and Telegram setup operations.
"""

from __future__ import annotations

from io import BytesIO
from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import (
    InsufficientPermissionsException,
    ResumeNotFoundException,
    UserNotFoundException,
)
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.encryption_service import EncryptionService
from app.services.resume_service import ResumeService
from app.services.user_service import UserService


FERNET_TEST_KEY = "c2VjcmV0LWtleS1mb3ItdGVzdGluZy0zMi1ieXRlcw=="


@pytest.fixture()
def mock_resume_service():
    svc = MagicMock(spec=ResumeService)
    svc.upload_resume.return_value = "resumes/user-id/resume.pdf"
    svc.get_resume_url.return_value = "https://s3.example.com/presigned-url"
    return svc


@pytest.fixture()
def user_service(app, db, mock_resume_service):
    with app.app_context():
        return UserService(
            user_repo=UserRepository(),
            event_repo=EventRepository(),
            encryption_service=EncryptionService(FERNET_TEST_KEY),
            resume_service=mock_resume_service,
        )


class TestGetProfile:
    def test_get_profile_success(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory(email="profile@example.com")
            db.session.commit()

            result = user_service.get_profile(str(user.id))
            assert result.email == "profile@example.com"

    def test_get_profile_not_found(self, app, user_service, db):
        with app.app_context():
            with pytest.raises(UserNotFoundException):
                user_service.get_profile("00000000-0000-0000-0000-000000000000")


class TestUpdateProfile:
    def test_update_username(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory(username="original_name")
            db.session.commit()

            updated = user_service.update_profile(str(user.id), {"username": "new_name"})
            assert updated.username == "new_name"

    def test_update_email_lowercased(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory(email="old@example.com")
            db.session.commit()

            updated = user_service.update_profile(str(user.id), {"email": "NEW@EXAMPLE.COM"})
            assert updated.email == "new@example.com"


class TestPreferences:
    def test_get_preferences(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory(target_job_title="Data Scientist", years_experience=5)
            db.session.commit()

            prefs = user_service.get_preferences(str(user.id))
            assert prefs["target_job_title"] == "Data Scientist"
            assert prefs["years_experience"] == 5

    def test_update_preferences(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory()
            db.session.commit()

            updated = user_service.update_preferences(
                str(user.id),
                {"target_job_title": "ML Engineer", "years_experience": 3},
            )
            assert updated.target_job_title == "ML Engineer"
            assert updated.years_experience == 3


class TestResumeOperations:
    def test_upload_resume(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory()
            db.session.commit()

            fake_file = BytesIO(b"%PDF-1.4 fake content")
            s3_key = user_service.upload_resume(str(user.id), fake_file, "resume.pdf")
            assert s3_key == "resumes/user-id/resume.pdf"

    def test_get_resume_url_success(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory(resume_s3_key="resumes/test/resume.pdf")
            db.session.commit()

            url = user_service.get_resume_url(str(user.id))
            assert "s3.example.com" in url

    def test_get_resume_url_not_found(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory()  # no resume_s3_key
            db.session.commit()

            with pytest.raises(ResumeNotFoundException):
                user_service.get_resume_url(str(user.id))


class TestTelegramSetup:
    def test_setup_telegram(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory()
            db.session.commit()

            result = user_service.setup_telegram(str(user.id), "987654321")
            assert result is True

            from app.repositories.user_repository import UserRepository
            updated = UserRepository().get_by_id(str(user.id))
            assert updated.telegram_chat_id == "987654321"
            assert updated.telegram_verified is True


class TestLinkedInAuth:
    def test_save_and_retrieve_linkedin_auth(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory()
            db.session.commit()

            state = {"access_token": "tok123", "refresh_token": "ref456"}
            user_service.save_linkedin_auth(str(user.id), state)

            result = user_service.get_linkedin_auth(str(user.id))
            assert result["connected"] is True
            assert result["state"]["access_token"] == "tok123"

    def test_clear_linkedin_auth(self, app, user_service, user_factory, db):
        with app.app_context():
            user = user_factory()
            db.session.commit()

            user_service.save_linkedin_auth(str(user.id), {"token": "abc"})
            user_service.clear_linkedin_auth(str(user.id))

            result = user_service.get_linkedin_auth(str(user.id))
            assert result["connected"] is False
