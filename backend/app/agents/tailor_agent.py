"""
TailorAgent — tailors a user's resume to a specific job description using
the Groq API (llama-3.1-8b-instant).
"""

from __future__ import annotations

import re

import structlog
from groq import Groq

from app.exceptions import TailorAgentException

log = structlog.get_logger(__name__)

_GROQ_MODEL = "llama-3.1-8b-instant"

_TAILOR_PROMPT = """You are an expert resume writer and career coach.
Your task is to tailor the candidate's base resume to better match the provided job description.

Rules:
1. Keep all facts truthful — do NOT invent experience or credentials.
2. Reorder and reframe existing bullet points to emphasise relevance.
3. Incorporate relevant keywords from the job description naturally.
4. Maintain professional tone and standard resume formatting.
5. Return ONLY the tailored resume text — no commentary, no explanation.

---
JOB DESCRIPTION:
{job_description}

---
BASE RESUME:
{base_resume}

---
TAILORED RESUME:"""


class TailorAgent:
    """
    Rewrites a user's resume to better match a specific job posting.

    Args:
        user_id: The user's ID (for logging context).
        groq_api_key: Groq API key.
        resume_service: A :class:`ResumeService` instance for S3 operations.
    """

    def __init__(
        self,
        user_id: str,
        groq_api_key: str,
        resume_service,  # ResumeService — avoids circular import
    ) -> None:
        self._user_id = user_id
        self._groq = Groq(api_key=groq_api_key)
        self._resume_service = resume_service

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def tailor_resume(self, job_description: str, base_resume: str) -> str:
        """
        Generate a tailored resume for the given job description.

        Args:
            job_description: Full job description text.
            base_resume: The user's original resume text.

        Returns:
            The tailored resume as a plain-text string.

        Raises:
            TailorAgentException: If the Groq API call fails.
        """
        log.info("tailoring_resume", user_id=self._user_id)

        prompt = _TAILOR_PROMPT.format(
            job_description=job_description[:3000],
            base_resume=base_resume[:4000],
        )

        try:
            response = self._groq.chat.completions.create(
                model=_GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.3,
            )
            tailored = response.choices[0].message.content.strip()
        except Exception as exc:
            log.error("tailor_groq_failed", user_id=self._user_id, error=str(exc))
            raise TailorAgentException(f"Resume tailoring failed: {exc}") from exc

        if not tailored:
            raise TailorAgentException("Groq returned an empty tailored resume.")

        log.info(
            "resume_tailored",
            user_id=self._user_id,
            output_length=len(tailored),
        )
        return tailored

    def upload_tailored_resume(
        self, user_id: str, application_id: str, resume_content: str
    ) -> str:
        """
        Upload the tailored resume to S3.

        Args:
            user_id: Owner of the resume.
            application_id: The associated application ID (used in the S3 key).
            resume_content: Tailored resume text.

        Returns:
            The S3 key of the uploaded file.

        Raises:
            TailorAgentException: On S3 upload failure.
        """
        try:
            s3_key = self._resume_service.upload_tailored_resume(
                user_id=user_id,
                application_id=application_id,
                content=resume_content,
            )
        except Exception as exc:
            raise TailorAgentException(f"Failed to upload tailored resume: {exc}") from exc

        log.info(
            "tailored_resume_uploaded",
            user_id=user_id,
            application_id=application_id,
            s3_key=s3_key,
        )
        return s3_key
