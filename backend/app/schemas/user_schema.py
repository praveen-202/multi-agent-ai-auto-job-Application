"""
Marshmallow schemas for user-related request validation and serialisation.
"""

from __future__ import annotations

from marshmallow import Schema, ValidationError, fields, validate, validates, validates_schema

from app.utils.validators import is_valid_email, is_valid_username, validate_password_strength


class UserSignupSchema(Schema):
    """Validates the POST /api/v1/auth/register request body."""

    email = fields.Email(required=True)
    username = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100),
    )
    password = fields.Str(required=True, load_only=True)

    @validates("email")
    def validate_email(self, value: str) -> str:
        if not is_valid_email(value):
            raise ValidationError("Invalid email format.")
        return value.lower().strip()

    @validates("username")
    def validate_username(self, value: str) -> str:
        if not is_valid_username(value):
            raise ValidationError(
                "Username may only contain letters, digits, underscores, and hyphens."
            )
        return value

    @validates("password")
    def validate_password(self, value: str) -> str:
        errors = validate_password_strength(value)
        if errors:
            raise ValidationError(errors)
        return value


class UserLoginSchema(Schema):
    """Validates the POST /api/v1/auth/login request body."""

    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)


class UserProfileUpdateSchema(Schema):
    """Validates the PATCH /api/v1/users/<user_id>/profile request body."""

    username = fields.Str(validate=validate.Length(min=3, max=100), load_default=None)
    email = fields.Email(load_default=None)

    @validates("username")
    def validate_username(self, value: str | None) -> str | None:
        if value is not None and not is_valid_username(value):
            raise ValidationError(
                "Username may only contain letters, digits, underscores, and hyphens."
            )
        return value

    @validates_schema
    def validate_at_least_one_field(self, data: dict, **kwargs) -> None:
        if not any(v is not None for v in data.values()):
            raise ValidationError("At least one field must be provided for update.")


class UserPreferencesSchema(Schema):
    """Validates PATCH /api/v1/users/<user_id>/preferences."""

    target_job_title = fields.Str(
        validate=validate.Length(max=255), load_default=None, allow_none=True
    )
    target_location = fields.Str(
        validate=validate.Length(max=255), load_default=None, allow_none=True
    )
    years_experience = fields.Int(
        validate=validate.Range(min=0, max=60), load_default=None, allow_none=True
    )


class TelegramSetupSchema(Schema):
    """Validates PATCH /api/v1/users/<user_id>/telegram-setup."""

    chat_id = fields.Str(required=True, validate=validate.Length(min=1, max=100))


class ForgotPasswordSchema(Schema):
    """Validates POST /api/v1/auth/forgot-password."""

    email = fields.Email(required=True)


class ResetPasswordSchema(Schema):
    """Validates POST /api/v1/auth/reset-password."""

    token = fields.Str(required=True)
    new_password = fields.Str(required=True, load_only=True)

    @validates("new_password")
    def validate_new_password(self, value: str) -> str:
        errors = validate_password_strength(value)
        if errors:
            raise ValidationError(errors)
        return value


class VerifyEmailSchema(Schema):
    """Validates POST /api/v1/auth/verify-email."""

    token = fields.Str(required=True)


class LinkedInAuthSchema(Schema):
    """Validates POST /api/v1/users/<user_id>/linkedin-auth."""

    access_token = fields.Str(required=True)
    refresh_token = fields.Str(load_default=None, allow_none=True)
    expires_in = fields.Int(load_default=None, allow_none=True)
    scope = fields.Str(load_default=None, allow_none=True)
    cookies = fields.List(fields.Dict(), load_default=None, allow_none=True)


class UserResponseSchema(Schema):
    """Serialises a User model for API responses."""

    id = fields.Str(dump_default=None)
    email = fields.Email(dump_default=None)
    username = fields.Str(dump_default=None)
    is_active = fields.Bool(dump_default=None)
    email_verified = fields.Bool(dump_default=None)
    created_at = fields.DateTime(dump_default=None)
    updated_at = fields.DateTime(dump_default=None)
    last_login = fields.DateTime(allow_none=True, dump_default=None)
    target_job_title = fields.Str(allow_none=True, dump_default=None)
    target_location = fields.Str(allow_none=True, dump_default=None)
    years_experience = fields.Int(allow_none=True, dump_default=None)
    telegram_chat_id = fields.Str(allow_none=True, dump_default=None)
    telegram_verified = fields.Bool(dump_default=None)
    has_resume = fields.Method("get_has_resume")
    has_linkedin = fields.Method("get_has_linkedin")

    def get_has_resume(self, obj) -> bool:
        return bool(getattr(obj, "resume_s3_key", None))

    def get_has_linkedin(self, obj) -> bool:
        return bool(getattr(obj, "linkedin_state_encrypted", None))
