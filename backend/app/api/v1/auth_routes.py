"""
Authentication routes — /api/v1/auth/

Endpoints:
  POST /register           — Create a new account
  POST /verify-email       — Verify email with token
  POST /login              — Email + password → JWT
  POST /refresh            — Refresh access token
  POST /logout             — Invalidate tokens
  POST /forgot-password    — Request password-reset email
  POST /reset-password     — Set new password with reset token
  GET  /me                 — Return current user profile
"""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import (
    ForgotPasswordSchema,
    ResetPasswordSchema,
    UserLoginSchema,
    UserResponseSchema,
    UserSignupSchema,
    VerifyEmailSchema,
)
from app.services.auth_service import AuthService
from app.services.email_service import EmailService

auth_bp = Blueprint("auth", __name__)

# ---------------------------------------------------------------------------
# Schema singletons
# ---------------------------------------------------------------------------
_signup_schema = UserSignupSchema()
_login_schema = UserLoginSchema()
_verify_schema = VerifyEmailSchema()
_forgot_schema = ForgotPasswordSchema()
_reset_schema = ResetPasswordSchema()
_user_response = UserResponseSchema()


def _make_service() -> AuthService:
    """Build an AuthService instance with all dependencies."""
    from flask import current_app

    user_repo = UserRepository()
    event_repo = EventRepository()
    email_svc = EmailService(
        gmail_address=current_app.config.get("GMAIL_ADDRESS", ""),
        gmail_app_password=current_app.config.get("GMAIL_APP_PASSWORD", ""),
        frontend_url=current_app.config.get("FRONTEND_URL", "http://localhost:3000"),
        from_name=current_app.config.get("EMAIL_FROM_NAME", "AutoJobApp"),
    )
    return AuthService(user_repo, event_repo, email_svc)


def _ok(data=None, message="OK", code="OK", meta_extra: dict | None = None) -> tuple:
    """Build a standard success response."""
    request_id = getattr(g, "request_id", "unknown")
    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
    }
    if meta_extra:
        meta.update(meta_extra)
    body = {
        "status": "success",
        "code": code,
        "message": message,
        "data": data,
        "meta": meta,
        "errors": [],
    }
    return jsonify(body), 200


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@auth_bp.post("/register")
def register():
    """Create a new user account."""
    data = _signup_schema.load(request.get_json(force=True) or {})
    service = _make_service()
    user = service.register_user(
        email=data["email"],
        username=data["username"],
        password=data["password"],
    )
    return _ok(
        data={"user_id": str(user.id), "email": user.email},
        message="Registration successful. Please check your email to verify your account.",
    )


@auth_bp.post("/verify-email")
def verify_email():
    """Verify a user's email address using the one-time token."""
    data = _verify_schema.load(request.get_json(force=True) or {})
    service = _make_service()
    service.verify_email(data["token"])
    return _ok(message="Email verified successfully. You can now log in.")


@auth_bp.post("/login")
def login():
    """Authenticate with email + password and receive JWT tokens."""
    data = _login_schema.load(request.get_json(force=True) or {})
    service = _make_service()
    access_token, refresh_token = service.login(data["email"], data["password"])
    return _ok(
        data={"access_token": access_token, "refresh_token": refresh_token, "token_type": "Bearer"},
        message="Login successful.",
    )


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    """Exchange a valid refresh token for a new access token."""
    # flask-jwt-extended validates the refresh token; we just issue a new access token
    user_id = get_jwt_identity()
    service = _make_service()
    # Build a fake token string — easier to use create_access_token directly
    from flask_jwt_extended import create_access_token
    new_access = create_access_token(identity=str(user_id))
    return _ok(
        data={"access_token": new_access, "token_type": "Bearer"},
        message="Token refreshed.",
    )


@auth_bp.post("/logout")
@jwt_required()
def logout():
    """Invalidate the current access token by adding its JTI to the blocklist."""
    jti = get_jwt().get("jti")
    user_id = get_jwt_identity()
    service = _make_service()
    service.logout(user_id=user_id, jti=jti)
    return _ok(message="Logged out successfully.")


@auth_bp.post("/forgot-password")
def forgot_password():
    """Request a password-reset email."""
    data = _forgot_schema.load(request.get_json(force=True) or {})
    service = _make_service()
    service.forgot_password(data["email"])
    return _ok(
        message=(
            "If an account with that email exists, a password-reset link has been sent."
        )
    )


@auth_bp.post("/reset-password")
def reset_password():
    """Set a new password using a valid reset token."""
    data = _reset_schema.load(request.get_json(force=True) or {})
    service = _make_service()
    service.reset_password(data["token"], data["new_password"])
    return _ok(message="Password reset successfully. You can now log in with your new password.")


@auth_bp.get("/me")
@jwt_required()
def me():
    """Return the current authenticated user's profile."""
    user_id = get_jwt_identity()
    service = _make_service()
    user = service.get_current_user(user_id)
    return _ok(
        data=_user_response.dump(user),
        message="Profile retrieved successfully.",
    )
