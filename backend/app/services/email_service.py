"""
EmailService — Gmail SMTP email delivery (free, no third-party API needed).

Uses Python's built-in smtplib + ssl. Requires a Gmail account with
2-Step Verification enabled and an App Password generated at:
  https://myaccount.google.com → Security → App Passwords

Set in .env:
    GMAIL_ADDRESS=yourname@gmail.com
    GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx   (16-char app password)
"""

from __future__ import annotations

import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import structlog

from app.exceptions import EmailServiceException

log = structlog.get_logger(__name__)

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587


class EmailService:
    """
    Sends transactional emails via Gmail SMTP.

    Args:
        gmail_address: The Gmail address to send from.
        gmail_app_password: The 16-character App Password (not your Gmail login password).
        frontend_url: Base URL of the frontend, used to build links in emails.
        from_name: Display name shown in the From field.
    """

    def __init__(
        self,
        gmail_address: str,
        gmail_app_password: str,
        frontend_url: str,
        from_name: str = "AutoJobApp",
    ) -> None:
        self._gmail_address = gmail_address
        self._gmail_app_password = gmail_app_password
        self._frontend_url = frontend_url.rstrip("/")
        self._from_name = from_name

    # ------------------------------------------------------------------ #
    # Public methods
    # ------------------------------------------------------------------ #

    def send_verification_email(self, to_email: str, username: str, token: str) -> bool:
        """Send an email-verification message with a one-time link."""
        verify_url = f"{self._frontend_url}/verify-email?token={token}"
        subject = "Verify your AutoJobApp account"
        html = _build_verification_html(username, verify_url)
        plain = (
            f"Hi {username},\n\n"
            f"Click the link below to verify your email address:\n{verify_url}\n\n"
            "This link expires in 24 hours.\n\nAutoJobApp Team"
        )
        self._send(to_email, subject, html, plain)
        log.info("verification_email_sent", to_email=to_email)
        return True

    def send_password_reset_email(self, to_email: str, username: str, token: str) -> bool:
        """Send a password-reset email with a time-limited link."""
        reset_url = f"{self._frontend_url}/reset-password?token={token}"
        subject = "Reset your AutoJobApp password"
        html = _build_reset_html(username, reset_url)
        plain = (
            f"Hi {username},\n\n"
            f"Click the link below to reset your password:\n{reset_url}\n\n"
            "This link expires in 1 hour.\n\n"
            "If you did not request this, you can safely ignore this email.\n\n"
            "AutoJobApp Team"
        )
        self._send(to_email, subject, html, plain)
        log.info("password_reset_email_sent", to_email=to_email)
        return True

    def send_followup_email(
        self,
        to_email: str,
        applicant_name: str,
        job_title: str,
        company: str,
    ) -> bool:
        """Send a professional follow-up email to an HR contact."""
        subject = f"Following up on my application for {job_title} at {company}"
        html = _build_followup_html(applicant_name, job_title, company)
        plain = (
            f"Dear Hiring Manager,\n\n"
            f"I am writing to follow up on my recent application for the {job_title} "
            f"position at {company}.\n\n"
            "I remain very enthusiastic about this opportunity and would welcome the "
            "chance to discuss how my experience aligns with your team's needs.\n\n"
            "Please do not hesitate to reach out if you need any additional information.\n\n"
            f"Best regards,\n{applicant_name}"
        )
        self._send(to_email, subject, html, plain)
        log.info("followup_email_sent", to_email=to_email, job_title=job_title, company=company)
        return True

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    def _send(self, to_email: str, subject: str, html: str, plain: str) -> None:
        """Connect to Gmail SMTP and send the message."""
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{self._from_name} <{self._gmail_address}>"
        msg["To"] = to_email

        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(html, "html"))

        context = ssl.create_default_context()
        try:
            with smtplib.SMTP(GMAIL_SMTP_HOST, GMAIL_SMTP_PORT) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(self._gmail_address, self._gmail_app_password)
                server.sendmail(self._gmail_address, to_email, msg.as_string())
        except smtplib.SMTPAuthenticationError as exc:
            raise EmailServiceException(
                "Gmail authentication failed. Check GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env"
            ) from exc
        except Exception as exc:
            raise EmailServiceException(f"Failed to send email to {to_email}: {exc}") from exc


# ---------------------------------------------------------------------------
# HTML templates
# ---------------------------------------------------------------------------

def _build_verification_html(username: str, verify_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
  <h2 style="color:#4f46e5">Verify your AutoJobApp account</h2>
  <p>Hi <strong>{username}</strong>,</p>
  <p>Thank you for registering. Click the button below to verify your email address.</p>
  <a href="{verify_url}" style="display:inline-block;padding:12px 24px;background:#4f46e5;
     color:#fff;text-decoration:none;border-radius:6px;margin:16px 0;font-weight:bold">
    Verify Email
  </a>
  <p style="color:#666;font-size:13px">
    Or copy this link: <a href="{verify_url}">{verify_url}</a>
  </p>
  <p style="color:#999;font-size:12px">
    This link expires in 24 hours. If you did not create an account, ignore this email.
  </p>
</body>
</html>"""


def _build_reset_html(username: str, reset_url: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
  <h2 style="color:#4f46e5">Reset your password</h2>
  <p>Hi <strong>{username}</strong>,</p>
  <p>We received a request to reset your AutoJobApp password.</p>
  <a href="{reset_url}" style="display:inline-block;padding:12px 24px;background:#dc2626;
     color:#fff;text-decoration:none;border-radius:6px;margin:16px 0;font-weight:bold">
    Reset Password
  </a>
  <p style="color:#666;font-size:13px">
    Or copy this link: <a href="{reset_url}">{reset_url}</a>
  </p>
  <p style="color:#999;font-size:12px">
    This link expires in 1 hour. If you did not request a reset, ignore this email.
  </p>
</body>
</html>"""


def _build_followup_html(applicant_name: str, job_title: str, company: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px">
  <p>Dear Hiring Manager,</p>
  <p>
    I am writing to follow up on my recent application for the
    <strong>{job_title}</strong> position at <strong>{company}</strong>.
  </p>
  <p>
    I remain very enthusiastic about this opportunity and would welcome the
    chance to discuss how my experience aligns with your team's needs.
  </p>
  <p>Please do not hesitate to reach out if you need any additional information.</p>
  <p>Best regards,<br><strong>{applicant_name}</strong></p>
</body>
</html>"""
