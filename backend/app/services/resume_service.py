"""
ResumeService — local disk resume storage (development mode).

Files are stored under RESUME_UPLOAD_DIR (default: backend/uploads/resumes/).
Switch to S3 by restoring the boto3 implementation when AWS credentials are available.
"""

from __future__ import annotations

import os
import uuid
from typing import BinaryIO

import structlog

from app.exceptions import (
    FileTooLargeException,
    InvalidFileTypeException,
    ResumeNotFoundException,
    StorageServiceException,
)
from app.utils.constants import FileConfig

log = structlog.get_logger(__name__)

# Base directory for uploaded resumes (relative to the backend root)
_UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "resumes")


def _extract_pdf_text(path: str) -> str:
    """Extract plain text from a PDF file using pdfminer.six."""
    from pdfminer.high_level import extract_text
    text = extract_text(path)
    return text or ""


def _abs(path: str) -> str:
    """Return absolute path, creating parent dirs as needed."""
    full = os.path.normpath(os.path.join(_UPLOAD_DIR, path))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    return full


class ResumeService:
    """
    Manages resume file storage on local disk (dev) or S3 (prod).

    Constructor accepts the same signature as the S3 version so the
    factory in users_routes.py does not need to change.
    """

    def __init__(
        self,
        bucket: str = "",
        aws_access_key_id: str = "",
        aws_secret_access_key: str = "",
        aws_region: str = "us-east-1",
    ) -> None:
        # Credentials intentionally ignored — local storage only
        os.makedirs(_UPLOAD_DIR, exist_ok=True)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def upload_resume(self, user_id: str, file_obj: BinaryIO, filename: str) -> str:
        self._validate_extension(filename)
        content = file_obj.read()
        self._validate_size(content)

        ext = filename.rsplit(".", 1)[-1].lower()
        key = f"{user_id}/resume.{ext}"
        path = _abs(key)

        try:
            with open(path, "wb") as f:
                f.write(content)
        except OSError as exc:
            raise StorageServiceException(f"Local upload failed: {exc}") from exc

        log.info("resume_uploaded_local", user_id=user_id, path=path, size_bytes=len(content))
        return key

    def get_resume_url(self, s3_key: str, expires_in: int = 3600) -> str:
        path = _abs(s3_key)
        if not os.path.exists(path):
            raise ResumeNotFoundException()
        # Return a local download URL — the frontend can fetch via the /resume endpoint
        return f"/api/v1/uploads/resumes/{s3_key}"

    def upload_tailored_resume(
        self, user_id: str, application_id: str, content: str
    ) -> str:
        key = f"{user_id}/tailored/{application_id}.txt"
        path = _abs(key)

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        except OSError as exc:
            raise StorageServiceException(f"Local upload failed: {exc}") from exc

        log.info("tailored_resume_uploaded_local", user_id=user_id, application_id=application_id)
        return key

    def download_resume_content(self, s3_key: str) -> str:
        path = _abs(s3_key)
        if not os.path.exists(path):
            raise ResumeNotFoundException()
        ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
        try:
            if ext == "pdf":
                return _extract_pdf_text(path)
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        except (ResumeNotFoundException, StorageServiceException):
            raise
        except Exception as exc:
            raise StorageServiceException(f"Could not read resume: {exc}") from exc

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _validate_extension(filename: str) -> None:
        if "." not in filename:
            raise InvalidFileTypeException()
        ext = filename.rsplit(".", 1)[-1].lower()
        if ext not in FileConfig.ALLOWED_RESUME_EXTENSIONS:
            raise InvalidFileTypeException(
                f"File extension '.{ext}' is not allowed. "
                f"Allowed: {', '.join(FileConfig.ALLOWED_RESUME_EXTENSIONS)}"
            )

    @staticmethod
    def _validate_size(content: bytes) -> None:
        if len(content) > FileConfig.MAX_RESUME_SIZE_BYTES:
            raise FileTooLargeException()
