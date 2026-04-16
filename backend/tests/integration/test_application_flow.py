"""
Integration tests for the application management flow.

Tests list, get, approve, reject, stats, and timeline endpoints
via the HTTP API with JWT authentication.
"""

from __future__ import annotations

import json
import uuid

import pytest

from app.models import db as _db
from app.utils.constants import ApplicationStatus


def _auth_get(client, path, headers):
    return client.get(path, headers=headers)


def _auth_patch(client, path, headers, payload=None):
    return client.patch(
        path,
        data=json.dumps(payload or {}),
        content_type="application/json",
        headers=headers,
    )


@pytest.fixture()
def jwt_user_and_headers(app, verified_user, db):
    """Return (user, headers) for an authenticated verified user."""
    with app.app_context():
        from flask_jwt_extended import create_access_token
        token = create_access_token(identity=str(verified_user.id))
    return verified_user, {"Authorization": f"Bearer {token}"}


class TestListApplications:
    def test_list_empty(self, client, jwt_user_and_headers):
        user, headers = jwt_user_and_headers
        resp = _auth_get(client, "/api/v1/applications/", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["status"] == "success"
        assert body["data"] == []
        assert body["meta"]["pagination"]["total"] == 0

    def test_list_with_applications(self, client, jwt_user_and_headers, application_factory, db):
        user, headers = jwt_user_and_headers
        application_factory(user=user)
        application_factory(user=user)
        _db.session.commit()

        resp = _auth_get(client, "/api/v1/applications/", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert len(body["data"]) == 2
        assert body["meta"]["pagination"]["total"] == 2

    def test_list_filter_by_status(self, client, jwt_user_and_headers, application_factory, db):
        user, headers = jwt_user_and_headers
        application_factory(user=user, status="PENDING")
        application_factory(user=user, status="APPLIED")
        _db.session.commit()

        resp = _auth_get(client, "/api/v1/applications/?status=PENDING", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert all(a["status"] == "PENDING" for a in body["data"])

    def test_list_pagination(self, client, jwt_user_and_headers, application_factory, db):
        user, headers = jwt_user_and_headers
        for i in range(5):
            application_factory(
                user=user,
                job_url=f"https://linkedin.com/jobs/{i}",
            )
        _db.session.commit()

        resp = _auth_get(client, "/api/v1/applications/?page=1&limit=3", headers)
        body = resp.get_json()
        assert len(body["data"]) == 3
        assert body["meta"]["pagination"]["has_next"] is True


class TestGetApplication:
    def test_get_existing(self, client, jwt_user_and_headers, application_factory, db):
        user, headers = jwt_user_and_headers
        app_obj = application_factory(user=user)
        _db.session.commit()

        resp = _auth_get(client, f"/api/v1/applications/{app_obj.id}", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["data"]["id"] == str(app_obj.id)

    def test_get_not_found(self, client, jwt_user_and_headers):
        _, headers = jwt_user_and_headers
        fake_id = str(uuid.uuid4())
        resp = _auth_get(client, f"/api/v1/applications/{fake_id}", headers)
        assert resp.status_code == 404

    def test_get_other_users_application(
        self, client, jwt_user_and_headers, application_factory, user_factory, db
    ):
        """Cannot access another user's application."""
        _, headers = jwt_user_and_headers
        other_user = user_factory(email="other@example.com")
        _db.session.commit()
        other_app = application_factory(user=other_user)
        _db.session.commit()

        resp = _auth_get(client, f"/api/v1/applications/{other_app.id}", headers)
        assert resp.status_code in (403, 404)


class TestApproveReject:
    def test_approve_pending_application(
        self, client, jwt_user_and_headers, application_factory, db
    ):
        user, headers = jwt_user_and_headers
        app_obj = application_factory(user=user, status="PENDING")
        _db.session.commit()

        resp = _auth_patch(client, f"/api/v1/applications/{app_obj.id}/approve", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["data"]["status"] == "APPROVED"

    def test_approve_already_approved(
        self, client, jwt_user_and_headers, application_factory, db
    ):
        user, headers = jwt_user_and_headers
        app_obj = application_factory(user=user, status="APPROVED")
        _db.session.commit()

        resp = _auth_patch(client, f"/api/v1/applications/{app_obj.id}/approve", headers)
        assert resp.status_code == 422

    def test_reject_pending_application(
        self, client, jwt_user_and_headers, application_factory, db
    ):
        user, headers = jwt_user_and_headers
        app_obj = application_factory(user=user, status="PENDING")
        _db.session.commit()

        resp = _auth_patch(client, f"/api/v1/applications/{app_obj.id}/reject", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["data"]["status"] == "REJECTED"

    def test_reject_applied_application_fails(
        self, client, jwt_user_and_headers, application_factory, db
    ):
        user, headers = jwt_user_and_headers
        app_obj = application_factory(user=user, status="APPLIED")
        _db.session.commit()

        resp = _auth_patch(client, f"/api/v1/applications/{app_obj.id}/reject", headers)
        assert resp.status_code == 422


class TestStats:
    def test_stats_empty(self, client, jwt_user_and_headers):
        _, headers = jwt_user_and_headers
        resp = _auth_get(client, "/api/v1/applications/stats", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["data"]["total"] == 0

    def test_stats_with_data(self, client, jwt_user_and_headers, application_factory, db):
        user, headers = jwt_user_and_headers
        application_factory(user=user, status="APPLIED", job_url="https://example.com/1")
        application_factory(user=user, status="PENDING", job_url="https://example.com/2")
        application_factory(user=user, status="APPLIED", job_url="https://example.com/3")
        _db.session.commit()

        resp = _auth_get(client, "/api/v1/applications/stats", headers)
        body = resp.get_json()
        assert body["data"]["APPLIED"] == 2
        assert body["data"]["PENDING"] == 1
        assert body["data"]["total"] == 3


class TestTimeline:
    def test_timeline(self, client, jwt_user_and_headers, application_factory, db):
        user, headers = jwt_user_and_headers
        for i in range(3):
            application_factory(user=user, job_url=f"https://example.com/job/{i}")
        _db.session.commit()

        resp = _auth_get(client, "/api/v1/applications/timeline", headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert len(body["data"]) == 3
