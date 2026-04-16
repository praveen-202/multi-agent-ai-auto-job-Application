"""
Application-wide constants for the AutoJobApplication platform.
"""


class ApplicationStatus:
    """Valid statuses for a job application."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    IN_PROGRESS = "IN_PROGRESS"
    APPLIED = "APPLIED"
    FORM_REQUIRED = "FORM_REQUIRED"
    MANUAL_REQUIRED = "MANUAL_REQUIRED"  # RAG couldn't answer some questions — user input needed
    FAILED = "FAILED"
    REJECTED = "REJECTED"
    SKIPPED = "SKIPPED"

    ALL = [PENDING, APPROVED, IN_PROGRESS, APPLIED, FORM_REQUIRED, MANUAL_REQUIRED, FAILED, REJECTED, SKIPPED]
    TERMINAL = [APPLIED, FAILED, REJECTED, SKIPPED]
    ACTIVE = [PENDING, APPROVED, IN_PROGRESS, FORM_REQUIRED, MANUAL_REQUIRED]


class JobSource:
    """Supported job board sources."""

    LINKEDIN = "LINKEDIN"
    NAUKRI = "NAUKRI"
    INDEED = "INDEED"

    ALL = [LINKEDIN, NAUKRI, INDEED]


class EventType:
    """Types of events recorded in the audit log."""

    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    REGISTER = "REGISTER"
    EMAIL_VERIFIED = "EMAIL_VERIFIED"
    PASSWORD_RESET = "PASSWORD_RESET"
    SCOUT_STARTED = "SCOUT_STARTED"
    SCOUT_COMPLETED = "SCOUT_COMPLETED"
    SCOUT_CANCELLED = "SCOUT_CANCELLED"
    JOB_APPROVED = "JOB_APPROVED"
    JOB_REJECTED = "JOB_REJECTED"
    APPLICATION_STARTED = "APPLICATION_STARTED"
    APPLICATION_SUCCESS = "APPLICATION_SUCCESS"
    APPLICATION_FAILED = "APPLICATION_FAILED"
    FOLLOWUP_SENT = "FOLLOWUP_SENT"
    CONFIG_UPDATED = "CONFIG_UPDATED"
    RESUME_UPLOADED = "RESUME_UPLOADED"
    TELEGRAM_VERIFIED = "TELEGRAM_VERIFIED"
    LINKEDIN_AUTH_SAVED = "LINKEDIN_AUTH_SAVED"
    LINKEDIN_AUTH_CLEARED = "LINKEDIN_AUTH_CLEARED"


class TokenType:
    """JWT token types."""

    ACCESS = "access"
    REFRESH = "refresh"


class RateLimits:
    """Rate limit definitions (as flask-limiter strings)."""

    LOGIN = "5 per minute"
    REGISTER = "3 per minute"
    FORGOT_PASSWORD = "3 per hour"
    DEFAULT = "100 per minute"
    SCOUT = "2 per hour"


class FileConfig:
    """File upload constraints."""

    ALLOWED_RESUME_EXTENSIONS = {"pdf", "doc", "docx"}
    MAX_RESUME_SIZE_MB = 10
    MAX_RESUME_SIZE_BYTES = MAX_RESUME_SIZE_MB * 1024 * 1024


class PaginationDefaults:
    """Default pagination values."""

    DEFAULT_PAGE = 1
    DEFAULT_LIMIT = 20
    MAX_LIMIT = 100
