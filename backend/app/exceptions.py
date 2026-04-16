"""
Custom exception hierarchy for the AutoJobApplication platform.

All domain exceptions inherit from AppException, which carries an HTTP status
code and a machine-readable error code so that the global error handler can
translate them into the standard JSON response format without any additional
logic in individual routes or services.
"""

from http import HTTPStatus


class AppException(Exception):
    """
    Base exception for all application-level errors.

    Attributes:
        message: Human-readable description of the error.
        code: Machine-readable error code (used in API responses).
        http_status: HTTP status code to return to the client.
        extra: Optional dict of additional context for logging.
    """

    message: str = "An unexpected error occurred."
    code: str = "INTERNAL_ERROR"
    http_status: int = HTTPStatus.INTERNAL_SERVER_ERROR

    def __init__(
        self,
        message: str | None = None,
        code: str | None = None,
        http_status: int | None = None,
        extra: dict | None = None,
    ) -> None:
        self.message = message or self.__class__.message
        self.code = code or self.__class__.code
        self.http_status = http_status or self.__class__.http_status
        self.extra = extra or {}
        super().__init__(self.message)

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"message={self.message!r}, "
            f"code={self.code!r}, "
            f"http_status={self.http_status})"
        )


# ---------------------------------------------------------------------------
# Auth / User exceptions
# ---------------------------------------------------------------------------


class UserNotFoundException(AppException):
    """Raised when a user cannot be located by id or email."""

    message = "User not found."
    code = "USER_NOT_FOUND"
    http_status = HTTPStatus.NOT_FOUND


class UserAlreadyExistsException(AppException):
    """Raised on registration when email or username is already taken."""

    message = "A user with that email or username already exists."
    code = "USER_ALREADY_EXISTS"
    http_status = HTTPStatus.CONFLICT


class InvalidCredentialsException(AppException):
    """Raised when login credentials do not match any active account."""

    message = "Invalid email or password."
    code = "INVALID_CREDENTIALS"
    http_status = HTTPStatus.UNAUTHORIZED


class EmailNotVerifiedException(AppException):
    """Raised when the user tries to log in before verifying their email."""

    message = "Please verify your email address before logging in."
    code = "EMAIL_NOT_VERIFIED"
    http_status = HTTPStatus.FORBIDDEN


class InvalidTokenException(AppException):
    """Raised when an email-verification or password-reset token is bad."""

    message = "The provided token is invalid or has expired."
    code = "INVALID_TOKEN"
    http_status = HTTPStatus.BAD_REQUEST


class TokenExpiredException(AppException):
    """Raised when a JWT or one-time token has expired."""

    message = "The token has expired. Please request a new one."
    code = "TOKEN_EXPIRED"
    http_status = HTTPStatus.UNAUTHORIZED


class InsufficientPermissionsException(AppException):
    """Raised when the authenticated user lacks permission for an action."""

    message = "You do not have permission to perform this action."
    code = "FORBIDDEN"
    http_status = HTTPStatus.FORBIDDEN


class RateLimitExceededException(AppException):
    """Raised when a client exceeds a configured rate limit."""

    message = "Too many requests. Please try again later."
    code = "RATE_LIMIT_EXCEEDED"
    http_status = HTTPStatus.TOO_MANY_REQUESTS


# ---------------------------------------------------------------------------
# LinkedIn / OAuth exceptions
# ---------------------------------------------------------------------------


class LinkedInAuthException(AppException):
    """Raised for any failure in the LinkedIn OAuth flow."""

    message = "LinkedIn authentication failed."
    code = "LINKEDIN_AUTH_ERROR"
    http_status = HTTPStatus.BAD_GATEWAY


class LinkedInNotConnectedException(AppException):
    """Raised when a LinkedIn action is attempted without saved credentials."""

    message = "LinkedIn account not connected. Please authenticate first."
    code = "LINKEDIN_NOT_CONNECTED"
    http_status = HTTPStatus.UNPROCESSABLE_ENTITY


# ---------------------------------------------------------------------------
# Application exceptions
# ---------------------------------------------------------------------------


class ApplicationNotFoundException(AppException):
    """Raised when an application record cannot be found."""

    message = "Application not found."
    code = "APPLICATION_NOT_FOUND"
    http_status = HTTPStatus.NOT_FOUND


class ApplicationAlreadyExistsException(AppException):
    """Raised when creating a duplicate application for the same job URL."""

    message = "An application for this job already exists."
    code = "APPLICATION_ALREADY_EXISTS"
    http_status = HTTPStatus.CONFLICT


class ApplicationTimeoutException(AppException):
    """Raised when an automated application exceeds the time limit."""

    message = "The application attempt timed out."
    code = "APPLICATION_TIMEOUT"
    http_status = HTTPStatus.GATEWAY_TIMEOUT


class ApplicationStateException(AppException):
    """Raised when an invalid status transition is attempted."""

    message = "Invalid application state transition."
    code = "INVALID_STATE_TRANSITION"
    http_status = HTTPStatus.UNPROCESSABLE_ENTITY


# ---------------------------------------------------------------------------
# Agent exceptions
# ---------------------------------------------------------------------------


class ScoutAgentException(AppException):
    """Raised when the Scout agent encounters a fatal error."""

    message = "The scout agent failed to complete."
    code = "SCOUT_AGENT_ERROR"
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR


class TailorAgentException(AppException):
    """Raised when resume tailoring fails."""

    message = "Resume tailoring failed."
    code = "TAILOR_AGENT_ERROR"
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR


class ApplicantAgentException(AppException):
    """Raised when the applicant agent cannot submit a form."""

    message = "Automated application submission failed."
    code = "APPLICANT_AGENT_ERROR"
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR


# ---------------------------------------------------------------------------
# File / resume exceptions
# ---------------------------------------------------------------------------


class ResumeNotFoundException(AppException):
    """Raised when no resume has been uploaded for a user."""

    message = "No resume found for this user. Please upload a resume first."
    code = "RESUME_NOT_FOUND"
    http_status = HTTPStatus.NOT_FOUND


class InvalidFileTypeException(AppException):
    """Raised when an uploaded file has a disallowed extension."""

    message = "Invalid file type. Only PDF, DOC, and DOCX are allowed."
    code = "INVALID_FILE_TYPE"
    http_status = HTTPStatus.UNPROCESSABLE_ENTITY


class FileTooLargeException(AppException):
    """Raised when an uploaded file exceeds the size limit."""

    message = "File is too large. Maximum allowed size is 10 MB."
    code = "FILE_TOO_LARGE"
    http_status = HTTPStatus.REQUEST_ENTITY_TOO_LARGE


# ---------------------------------------------------------------------------
# External service exceptions
# ---------------------------------------------------------------------------


class EmailServiceException(AppException):
    """Raised when SendGrid fails to deliver an email."""

    message = "Email could not be delivered. Please try again later."
    code = "EMAIL_SERVICE_ERROR"
    http_status = HTTPStatus.BAD_GATEWAY


class StorageServiceException(AppException):
    """Raised when S3 upload/download fails."""

    message = "File storage operation failed."
    code = "STORAGE_ERROR"
    http_status = HTTPStatus.BAD_GATEWAY


class EncryptionException(AppException):
    """Raised for any Fernet encryption/decryption failure."""

    message = "Encryption operation failed."
    code = "ENCRYPTION_ERROR"
    http_status = HTTPStatus.INTERNAL_SERVER_ERROR
