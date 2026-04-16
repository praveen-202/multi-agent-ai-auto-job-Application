"""
Reusable validation helpers used across Marshmallow schemas and services.
"""

from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)
_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_\-]{3,100}$")


def is_valid_email(email: str) -> bool:
    """
    Return True if *email* looks like a valid RFC 5321 address.

    This is intentionally a lightweight check; the definitive validation
    happens when the user clicks the verification link.
    """
    return bool(_EMAIL_RE.match(email.strip()))


def is_valid_username(username: str) -> bool:
    """
    Return True if *username* matches the platform naming rules:
    3-100 characters, only letters, digits, underscores, and hyphens.
    """
    return bool(_USERNAME_RE.match(username))


# ---------------------------------------------------------------------------
# Password strength
# ---------------------------------------------------------------------------

_PASSWORD_MIN_LENGTH = 8
_PASSWORD_SPECIAL_CHARS = set("!@#$%^&*()_+-=[]{}|;':\",./<>?")


def validate_password_strength(password: str) -> list[str]:
    """
    Validate the strength of a password.

    Returns a (possibly empty) list of human-readable error messages.
    An empty list means the password is acceptable.

    Rules:
    - At least 8 characters long
    - Contains at least one uppercase letter
    - Contains at least one lowercase letter
    - Contains at least one digit
    - Contains at least one special character
    """
    errors: list[str] = []

    if len(password) < _PASSWORD_MIN_LENGTH:
        errors.append(
            f"Password must be at least {_PASSWORD_MIN_LENGTH} characters long."
        )

    if not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter.")

    if not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter.")

    if not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one digit.")

    if not any(c in _PASSWORD_SPECIAL_CHARS for c in password):
        errors.append(
            "Password must contain at least one special character "
            "(!@#$%^&*()_+-=[]{}|;':\",./<>?)."
        )

    return errors


def is_strong_password(password: str) -> bool:
    """Return True if *password* passes all strength rules."""
    return len(validate_password_strength(password)) == 0


# ---------------------------------------------------------------------------
# Sanitization helpers
# ---------------------------------------------------------------------------


def sanitize_string(value: str, max_length: int = 255) -> str:
    """
    Normalize unicode, strip leading/trailing whitespace, and truncate.

    Args:
        value: The raw input string.
        max_length: Maximum allowed length; excess characters are dropped.

    Returns:
        The sanitized string.
    """
    normalized = unicodedata.normalize("NFC", value)
    stripped = normalized.strip()
    return stripped[:max_length]


def normalize_email(email: str) -> str:
    """Lowercase and strip whitespace from an email address."""
    return email.strip().lower()
