"""
Webhook routes — /api/v1/webhooks/

Endpoints:
  POST /telegram — Receive Telegram Bot API updates

The Telegram webhook handles ``callback_query`` events generated when a user
taps an inline keyboard button (Approve / Reject) in the Telegram bot
notification message.

Button data format: ``approve:<application_id>`` or ``reject:<application_id>``
"""

from __future__ import annotations

import hashlib
import hmac
import json

import structlog
from flask import Blueprint, current_app, request

from app.models import db
from app.repositories.application_repository import ApplicationRepository
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.application_service import ApplicationService
from app.utils.constants import ApplicationStatus

log = structlog.get_logger(__name__)

webhooks_bp = Blueprint("webhooks", __name__)


def _send_telegram_message(chat_id: str | int, text: str) -> None:
    """
    Send a message back to the user via the Telegram Bot API.

    Uses a simple HTTP POST rather than a library to avoid pulling in
    additional dependencies that are not otherwise needed in this context.
    """
    import urllib.request

    token = current_app.config.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception as exc:
        log.warning("telegram_send_failed", error=str(exc))


def _answer_callback_query(callback_query_id: str, text: str = "") -> None:
    """Acknowledge a Telegram callback_query to dismiss the loading spinner."""
    import urllib.request

    token = current_app.config.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return

    url = f"https://api.telegram.org/bot{token}/answerCallbackQuery"
    payload = json.dumps({"callback_query_id": callback_query_id, "text": text}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception as exc:
        log.warning("telegram_answer_callback_failed", error=str(exc))


@webhooks_bp.post("/telegram")
def telegram_webhook():
    """
    Handle incoming Telegram Bot API updates.

    Supports:
      - ``callback_query`` — user tapped Approve or Reject inline button
      - ``message`` — used for initial bot setup (ignored here)

    The route always returns HTTP 200 so Telegram does not retry the delivery.
    """
    # Optionally validate the Telegram secret token header
    secret = current_app.config.get("TELEGRAM_WEBHOOK_SECRET", "")
    if secret:
        incoming_token = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not hmac.compare_digest(incoming_token, secret):
            log.warning("telegram_webhook_invalid_secret")
            # Still return 200 to avoid Telegram retries, but do nothing
            return "", 200

    try:
        update = request.get_json(force=True, silent=True) or {}
    except Exception:
        return "", 200

    log.debug("telegram_update_received", update_id=update.get("update_id"))

    # ------------------------------------------------------------------ #
    # Handle callback_query (button taps)
    # ------------------------------------------------------------------ #
    callback_query = update.get("callback_query")
    if callback_query:
        _handle_callback_query(callback_query)
        return "", 200

    # ------------------------------------------------------------------ #
    # Handle /start message (new user bot setup)
    # ------------------------------------------------------------------ #
    message = update.get("message", {})
    if message:
        text = message.get("text", "").strip()
        chat_id = message.get("chat", {}).get("id")
        if text.startswith("/start") and chat_id:
            _send_telegram_message(
                chat_id,
                "Welcome to <b>AutoJobApp</b>!\n\n"
                "To link this chat to your account, go to the app and use your "
                f"chat ID: <code>{chat_id}</code>",
            )

    return "", 200


def _handle_callback_query(callback_query: dict) -> None:
    """
    Parse and process an approve/reject callback_query.

    Expected ``data`` format: ``approve:<application_id>`` or
    ``reject:<application_id>``
    """
    callback_id = callback_query.get("id", "")
    chat_id = callback_query.get("from", {}).get("id") or (
        callback_query.get("message", {}).get("chat", {}).get("id")
    )
    data = callback_query.get("data", "")

    if not data or ":" not in data:
        _answer_callback_query(callback_id, "Invalid button data.")
        return

    action, _, application_id = data.partition(":")
    action = action.lower()

    if action not in ("approve", "reject"):
        _answer_callback_query(callback_id, "Unknown action.")
        return

    # Look up the application
    app_repo = ApplicationRepository()
    event_repo = EventRepository()
    user_repo = UserRepository()

    application = app_repo.get_by_id(application_id)
    if application is None:
        _answer_callback_query(callback_id, "Application not found.")
        return

    # Verify the Telegram user owns this application
    user = user_repo.get_by_id(str(application.user_id))
    if user is None or str(user.telegram_chat_id) != str(chat_id):
        _answer_callback_query(callback_id, "You are not authorised to act on this application.")
        return

    svc = ApplicationService(app_repo=app_repo, event_repo=event_repo)
    user_id = str(application.user_id)

    try:
        if action == "approve":
            if application.status != ApplicationStatus.PENDING:
                _answer_callback_query(
                    callback_id,
                    f"Cannot approve — current status is {application.status}.",
                )
                return
            updated = svc.approve_application(user_id, application_id)
            # Dispatch apply task
            try:
                from app.agents.tasks import apply_task
                apply_task.delay(user_id, application_id)
            except Exception:
                pass
            _answer_callback_query(callback_id, "Application approved! Starting automation...")
            _send_telegram_message(
                chat_id,
                f"Approved <b>{updated.job_title}</b> at <b>{updated.company}</b>. "
                "I'll start the application now.",
            )

        elif action == "reject":
            if application.status not in (ApplicationStatus.PENDING, ApplicationStatus.APPROVED):
                _answer_callback_query(
                    callback_id,
                    f"Cannot reject — current status is {application.status}.",
                )
                return
            updated = svc.reject_application(user_id, application_id)
            _answer_callback_query(callback_id, "Application rejected.")
            _send_telegram_message(
                chat_id,
                f"Rejected <b>{updated.job_title}</b> at <b>{updated.company}</b>.",
            )

    except Exception as exc:
        log.error(
            "telegram_callback_processing_failed",
            action=action,
            application_id=application_id,
            error=str(exc),
        )
        _answer_callback_query(callback_id, f"Error: {exc}")
