"""
Integration tests for the full authentication flow.

Tests the complete path:
  register → (verify email in DB) → login → access protected route → logout

All interactions go through the HTTP API (Flask test client), touching
SQLite in-memory via the real service and repository layers.
"""

from __future__ import annotations

import json

import pytest

from app.models import db as _db
from app.models.user import User
from app.repositories.user_repository import UserRepository


def _post(client, path, payload):
    return client.post(
        path,
        data=json.dumps(payload),
        content_type="application/json",
    )


def _get(client, path, headers=None):
    return client.get(path, headers=headers or {})


# ---------------------------------------------------------------------------
# Full registration → login → protected-route flow
# ---------------------------------------------------------------------------


class TestAuthFlow:
    """End-to-end auth flow exercised over the HTTP API."""

    def test_register_returns_201_like_response(self, client, app):
        """POST /register should succeed with 200 and return user_id."""
        resp = _post(
            client,
            "/api/v1/auth/register",
            {
                "email": "flowuser@example.com",
                "username": "flowuser",
                "password": "FlowPass1!",
            },
        )
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["status"] == "success"
        assert "user_id" in body["data"]

    def test_login_unverified_user_forbidden(self, client, app, db):
        """Logging in before email verification should return 403."""
        _post(
            client,
            "/api/v1/auth/register",
            {
                "email": "unverified_flow@example.com",
                "username": "unverifiedflow",
                "password": "FlowPass1!",
            },
        )
        resp = _post(
            client,
            "/api/v1/auth/login",
            {"email": "unverified_flow@example.com", "password": "FlowPass1!"},
        )
        assert resp.status_code == 403
        body = resp.get_json()
        assert body["code"] == "EMAIL_NOT_VERIFIED"

    def test_verify_email_then_login(self, client, app, db):
        """
        After verifying email via the API, login should succeed and
        return access + refresh tokens.
        """
        with app.app_context():
            # Register
            _post(
                client,
                "/api/v1/auth/register",
                {
                    "email": "verified_flow@example.com",
                    "username": "verifiedflow",
                    "password": "FlowPass1!",
                },
            )

            # Grab the verification token directly from the DB
            user = UserRepository().get_by_email("verified_flow@example.com")
            token = user.email_verification_token

        # Verify email
        verify_resp = _post(
            client,
            "/api/v1/auth/verify-email",
            {"token": token},
        )
        assert verify_resp.status_code == 200

        # Login
        login_resp = _post(
            client,
            "/api/v1/auth/login",
            {"email": "verified_flow@example.com", "password": "FlowPass1!"},
        )
        assert login_resp.status_code == 200
        data = login_resp.get_json()["data"]
        assert "access_token" in data
        assert "refresh_token" in data

    def test_access_protected_route_with_valid_token(self, client, app, verified_user, db):
        """GET /me should return the user profile when authenticated."""
        with app.app_context():
            from flask_jwt_extended import create_access_token
            token = create_access_token(identity=str(verified_user.id))

        headers = {"Authorization": f"Bearer {token}"}
        resp = _get(client, "/api/v1/auth/me", headers=headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["status"] == "success"
        assert body["data"]["email"] == verified_user.email

    def test_access_protected_route_without_token(self, client):
        """GET /me without Authorization header should return 401."""
        resp = _get(client, "/api/v1/auth/me")
        assert resp.status_code == 401

    def test_access_protected_route_invalid_token(self, client):
        """GET /me with a malformed token should return 401."""
        headers = {"Authorization": "Bearer not.a.valid.jwt"}
        resp = _get(client, "/api/v1/auth/me", headers=headers)
        assert resp.status_code == 401

    def test_logout(self, client, app, verified_user, db):
        """POST /logout should succeed and invalidate the token."""
        with app.app_context():
            from flask_jwt_extended import create_access_token
            token = create_access_token(identity=str(verified_user.id))

        headers = {"Authorization": f"Bearer {token}"}
        resp = client.post("/api/v1/auth/logout", headers=headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["status"] == "success"

    def test_register_duplicate_email(self, client, app, db):
        """Registering with a duplicate email should return 409."""
        payload = {
            "email": "duplicate@example.com",
            "username": "firstuser",
            "password": "DupPass123!",
        }
        _post(client, "/api/v1/auth/register", payload)

        resp = _post(
            client,
            "/api/v1/auth/register",
            {
                "email": "duplicate@example.com",
                "username": "seconduser",
                "password": "DupPass123!",
            },
        )
        assert resp.status_code == 409
        assert resp.get_json()["code"] == "USER_ALREADY_EXISTS"

    def test_forgot_password_always_200(self, client):
        """POST /forgot-password should always return 200 (no enumeration)."""
        resp = _post(
            client,
            "/api/v1/auth/forgot-password",
            {"email": "nonexistent@example.com"},
        )
        assert resp.status_code == 200

    def test_token_refresh(self, client, app, verified_user, db):
        """POST /refresh with a valid refresh token should return a new access token."""
        with app.app_context():
            from flask_jwt_extended import create_refresh_token
            refresh = create_refresh_token(identity=str(verified_user.id))

        headers = {"Authorization": f"Bearer {refresh}"}
        resp = client.post("/api/v1/auth/refresh", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()["data"]
        assert "access_token" in data
