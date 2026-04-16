"""
Application management routes — /api/v1/applications/

Endpoints:
  GET   /            — List applications with pagination + filters
  GET   /<app_id>    — Get single application
  PATCH /<app_id>/approve  — Approve a pending application
  PATCH /<app_id>/reject   — Reject an application
  GET   /stats       — Aggregated stats for current user
  GET   /timeline    — Recent applications timeline
"""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.repositories.application_repository import ApplicationRepository
from app.repositories.event_repository import EventRepository
from app.schemas.application_schema import (
    ApplicationFilterSchema,
    ApplicationSchema,
    ApplicationStatsSchema,
)
from app.services.application_service import ApplicationService

applications_bp = Blueprint("applications", __name__)

_filter_schema = ApplicationFilterSchema()
_app_schema = ApplicationSchema()
_stats_schema = ApplicationStatsSchema()


def _make_service() -> ApplicationService:
    return ApplicationService(
        app_repo=ApplicationRepository(),
        event_repo=EventRepository(),
    )


def _ok(data=None, message="OK", meta_extra: dict | None = None, status_code: int = 200) -> tuple:
    request_id = getattr(g, "request_id", "unknown")
    meta: dict = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
    }
    if meta_extra:
        meta.update(meta_extra)
    body = {
        "status": "success",
        "code": "OK",
        "message": message,
        "data": data,
        "meta": meta,
        "errors": [],
    }
    return jsonify(body), status_code


# ---------------------------------------------------------------------------
# List applications
# ---------------------------------------------------------------------------


@applications_bp.get("/")
@jwt_required()
def list_applications():
    """Return a paginated, optionally-filtered list of applications."""
    user_id = str(get_jwt_identity())
    filters = _filter_schema.load(request.args.to_dict())

    svc = _make_service()
    apps, total = svc.list_applications(
        user_id=user_id,
        status=filters.get("status"),
        source=filters.get("source"),
        date_from=filters.get("date_from"),
        date_to=filters.get("date_to"),
        page=filters.get("page", 1),
        limit=filters.get("limit", 20),
        sort_by=filters.get("sort_by", "recent"),
        date_posted=filters.get("date_posted"),
        experience=filters.get("experience"),
        company=filters.get("company"),
        job_type=filters.get("job_type"),
        remote=filters.get("remote"),
        easy_apply=filters.get("easy_apply"),
        location=filters.get("location"),
        industry=filters.get("industry"),
        job_function=filters.get("job_function"),
        min_score=filters.get("min_score"),
    )

    page = filters.get("page", 1)
    limit = filters.get("limit", 20)
    has_next = (page * limit) < total

    return _ok(
        data={
            "items": [_app_schema.dump(a) for a in apps],
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "has_next": has_next,
            },
        },
        message="Applications retrieved.",
    )


# ---------------------------------------------------------------------------
# Single application
# ---------------------------------------------------------------------------


@applications_bp.get("/<app_id>")
@jwt_required()
def get_application(app_id: str):
    user_id = str(get_jwt_identity())
    svc = _make_service()
    application = svc.get_application(user_id, app_id)
    return _ok(data=_app_schema.dump(application), message="Application retrieved.")


# ---------------------------------------------------------------------------
# Status transitions
# ---------------------------------------------------------------------------


@applications_bp.patch("/<app_id>/approve")
@jwt_required()
def approve_application(app_id: str):
    """Move a PENDING application to APPROVED."""
    user_id = str(get_jwt_identity())
    svc = _make_service()
    application = svc.approve_application(user_id, app_id)

    # Kick off the application automation task
    try:
        from app.agents.tasks import apply_task
        apply_task.delay(user_id, str(application.id))
    except Exception:
        pass  # Task dispatch failure should not block the HTTP response

    return _ok(data=_app_schema.dump(application), message="Application approved and queued.")


@applications_bp.patch("/<app_id>/reject")
@jwt_required()
def reject_application(app_id: str):
    """Move a PENDING or APPROVED application to REJECTED."""
    user_id = str(get_jwt_identity())
    svc = _make_service()
    application = svc.reject_application(user_id, app_id)
    return _ok(data=_app_schema.dump(application), message="Application rejected.")


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------


@applications_bp.get("/stats")
@jwt_required()
def get_stats():
    user_id = str(get_jwt_identity())
    svc = _make_service()
    stats = svc.get_stats(user_id)
    return _ok(data=_stats_schema.dump(stats), message="Stats retrieved.")


@applications_bp.get("/timeline")
@jwt_required()
def get_timeline():
    user_id = str(get_jwt_identity())
    svc = _make_service()
    apps = svc.get_timeline(user_id)
    return _ok(
        data=[_app_schema.dump(a) for a in apps],
        message="Timeline retrieved.",
    )


# ---------------------------------------------------------------------------
# Manual answers — RAG training from user input
# ---------------------------------------------------------------------------


@applications_bp.post("/<app_id>/manual-answers")
@jwt_required()
def submit_manual_answers(app_id: str):
    """
    Accept user-provided answers for a MANUAL_REQUIRED application.

    Body: { "answers": [{"question": "...", "answer": "..."}, ...] }

    Saves each Q&A as a vector embedding, updates pending_questions on the
    application, then re-queues the apply task.
    """
    user_id = str(get_jwt_identity())
    body = request.get_json(force=True, silent=True) or {}
    answers: list[dict] = body.get("answers", [])

    if not answers:
        return jsonify({"status": "error", "message": "No answers provided."}), 400

    repo = ApplicationRepository()
    application = repo.get_by_user_and_id(user_id, app_id)
    if application is None:
        return jsonify({"status": "error", "message": "Application not found."}), 404

    from app.utils.constants import ApplicationStatus
    if application.status not in (ApplicationStatus.MANUAL_REQUIRED, ApplicationStatus.FORM_REQUIRED):
        return jsonify({"status": "error", "message": "Application is not awaiting manual answers."}), 409

    # Save each answer as an embedding for future RAG use
    try:
        from app.services.embedding_service import EmbeddingService
        emb_svc = EmbeddingService()
        for qa in answers:
            q = qa.get("question", "").strip()
            a = qa.get("answer", "").strip()
            if q and a:
                emb_svc.save_answer(
                    user_id=user_id,
                    question=q,
                    answer=a,
                    application_id=app_id,
                    source="MANUAL",
                )
    except Exception as exc:
        import structlog as _sl
        _sl.get_logger(__name__).warning("manual_answer_embed_failed", error=str(exc))

    # Store answers on the application so the apply task can read them
    application.pending_questions = [
        {"question": qa.get("question", ""), "answer": qa.get("answer", "")}
        for qa in answers
        if qa.get("question") and qa.get("answer")
    ]
    application.status = ApplicationStatus.APPROVED  # reset so task picks it up
    repo.save(application)

    from app.models import db
    db.session.commit()

    # Re-queue the apply task
    try:
        from app.agents.tasks import apply_task
        apply_task.delay(user_id, app_id)
    except Exception:
        pass

    return _ok(
        data=_app_schema.dump(application),
        message="Answers saved. Application re-queued for auto-apply.",
    )
