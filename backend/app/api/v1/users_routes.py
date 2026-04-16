"""
User management routes — /api/v1/users/

All routes require authentication and enforce per-user resource ownership.

Endpoints:
  GET    /<user_id>/profile
  PATCH  /<user_id>/profile
  GET    /<user_id>/preferences
  PATCH  /<user_id>/preferences
  POST   /<user_id>/upload-resume
  GET    /<user_id>/resume
  PATCH  /<user_id>/telegram-setup
  GET    /<user_id>/linkedin-auth
  POST   /<user_id>/linkedin-auth
  DELETE /<user_id>/linkedin-auth
"""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.exceptions import InsufficientPermissionsException
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import (
    LinkedInAuthSchema,
    TelegramSetupSchema,
    UserPreferencesSchema,
    UserProfileUpdateSchema,
    UserResponseSchema,
)
from app.services.encryption_service import EncryptionService
from app.services.resume_service import ResumeService
from app.services.user_service import UserService

users_bp = Blueprint("users", __name__)

# Schema singletons
_profile_update = UserProfileUpdateSchema()
_prefs_schema = UserPreferencesSchema()
_telegram_schema = TelegramSetupSchema()
_linkedin_schema = LinkedInAuthSchema()
_user_response = UserResponseSchema()


def _require_self(user_id: str) -> None:
    """Raise InsufficientPermissionsException if the JWT identity != user_id."""
    identity = str(get_jwt_identity())
    if identity != str(user_id):
        raise InsufficientPermissionsException("You can only access your own resources.")


def _make_service() -> UserService:
    from flask import current_app

    user_repo = UserRepository()
    event_repo = EventRepository()
    enc_svc = EncryptionService(current_app.config.get("FERNET_KEY", ""))
    resume_svc = ResumeService(
        bucket=current_app.config.get("AWS_S3_BUCKET", ""),
        aws_access_key_id=current_app.config.get("AWS_ACCESS_KEY_ID", ""),
        aws_secret_access_key=current_app.config.get("AWS_SECRET_ACCESS_KEY", ""),
        aws_region=current_app.config.get("AWS_REGION", "us-east-1"),
    )
    return UserService(user_repo, event_repo, enc_svc, resume_svc)


def _ok(data=None, message="OK", status_code: int = 200) -> tuple:
    request_id = getattr(g, "request_id", "unknown")
    body = {
        "status": "success",
        "code": "OK",
        "message": message,
        "data": data,
        "meta": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
        },
        "errors": [],
    }
    return jsonify(body), status_code


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------


@users_bp.get("/<user_id>/profile")
@jwt_required()
def get_profile(user_id: str):
    _require_self(user_id)
    svc = _make_service()
    user = svc.get_profile(user_id)
    return _ok(data=_user_response.dump(user), message="Profile retrieved.")


@users_bp.patch("/<user_id>/profile")
@jwt_required()
def update_profile(user_id: str):
    _require_self(user_id)
    data = _profile_update.load(request.get_json(force=True) or {})
    # Remove None values
    payload = {k: v for k, v in data.items() if v is not None}
    svc = _make_service()
    user = svc.update_profile(user_id, payload)
    return _ok(data=_user_response.dump(user), message="Profile updated.")


# ---------------------------------------------------------------------------
# Preferences
# ---------------------------------------------------------------------------


@users_bp.get("/<user_id>/preferences")
@jwt_required()
def get_preferences(user_id: str):
    _require_self(user_id)
    svc = _make_service()
    prefs = svc.get_preferences(user_id)
    return _ok(data=prefs, message="Preferences retrieved.")


@users_bp.patch("/<user_id>/preferences")
@jwt_required()
def update_preferences(user_id: str):
    _require_self(user_id)
    data = _prefs_schema.load(request.get_json(force=True) or {})
    payload = {k: v for k, v in data.items() if v is not None}
    svc = _make_service()
    user = svc.update_preferences(user_id, payload)
    return _ok(
        data=svc.get_preferences(user_id),
        message="Preferences updated.",
    )


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------


@users_bp.post("/<user_id>/upload-resume")
@jwt_required()
def upload_resume(user_id: str):
    _require_self(user_id)
    if "resume" not in request.files:
        return jsonify({"status": "error", "code": "MISSING_FILE", "message": "No file uploaded.", "data": None, "meta": {}, "errors": []}), 400
    file = request.files["resume"]
    svc = _make_service()
    s3_key = svc.upload_resume(user_id, file.stream, file.filename or "resume")
    return _ok(data={"s3_key": s3_key}, message="Resume uploaded successfully.", status_code=201)


@users_bp.get("/<user_id>/resume")
@jwt_required()
def get_resume(user_id: str):
    _require_self(user_id)
    svc = _make_service()
    url = svc.get_resume_url(user_id)
    return _ok(data={"url": url, "expires_in": 3600}, message="Resume URL generated.")


# ---------------------------------------------------------------------------
# Telegram setup
# ---------------------------------------------------------------------------


@users_bp.patch("/<user_id>/telegram-setup")
@jwt_required()
def telegram_setup(user_id: str):
    _require_self(user_id)
    data = _telegram_schema.load(request.get_json(force=True) or {})
    svc = _make_service()
    svc.setup_telegram(user_id, data["chat_id"])
    return _ok(message="Telegram linked successfully.")


# ---------------------------------------------------------------------------
# LinkedIn OAuth
# ---------------------------------------------------------------------------


@users_bp.get("/<user_id>/linkedin-auth")
@jwt_required()
def get_linkedin_auth(user_id: str):
    _require_self(user_id)
    svc = _make_service()
    result = svc.get_linkedin_auth(user_id)
    return _ok(
        data={"connected": result["connected"]},
        message="LinkedIn connection status retrieved.",
    )


@users_bp.post("/<user_id>/linkedin-auth")
@jwt_required()
def save_linkedin_auth(user_id: str):
    _require_self(user_id)
    data = _linkedin_schema.load(request.get_json(force=True) or {})
    svc = _make_service()
    svc.save_linkedin_auth(user_id, data)
    return _ok(message="LinkedIn credentials saved.", status_code=201)


@users_bp.delete("/<user_id>/linkedin-auth")
@jwt_required()
def delete_linkedin_auth(user_id: str):
    _require_self(user_id)
    svc = _make_service()
    svc.clear_linkedin_auth(user_id)
    return _ok(message="LinkedIn credentials removed.")
