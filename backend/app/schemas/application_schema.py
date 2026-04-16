"""
Marshmallow schemas for application-related request validation and serialisation.
"""

from __future__ import annotations

from datetime import datetime

from marshmallow import Schema, ValidationError, fields, validate, validates

from app.utils.constants import ApplicationStatus, JobSource


class ApplicationSchema(Schema):
    """Full serialisation of a single Application model."""

    id = fields.Str(dump_default=None)
    user_id = fields.Str(dump_default=None)
    job_title = fields.Str(dump_default=None)
    company = fields.Str(dump_default=None)
    job_url = fields.Str(dump_default=None)
    source = fields.Str(dump_default=None)
    status = fields.Str(dump_default=None)
    match_score = fields.Int(allow_none=True, dump_default=None)
    match_reason = fields.Str(allow_none=True, dump_default=None)
    tailored_resume_url = fields.Str(allow_none=True, dump_default=None)
    applied_at = fields.DateTime(allow_none=True, dump_default=None)
    failed_at = fields.DateTime(allow_none=True, dump_default=None)
    failure_reason = fields.Str(allow_none=True, dump_default=None)
    followup_email_sent = fields.Bool(dump_default=None)
    followup_email_recipient = fields.Str(allow_none=True, dump_default=None)
    followup_sent_at = fields.DateTime(allow_none=True, dump_default=None)
    created_at = fields.DateTime(dump_default=None)
    updated_at = fields.DateTime(dump_default=None)


class ApplicationListSchema(Schema):
    """Serialises a paginated list of applications."""

    items = fields.List(fields.Nested(ApplicationSchema))
    total = fields.Int()
    page = fields.Int()
    limit = fields.Int()
    has_next = fields.Bool()


class ApplicationFilterSchema(Schema):
    """Validates query-string filters for GET /api/v1/applications/."""

    # Existing filters
    status = fields.Str(load_default=None, validate=validate.OneOf(ApplicationStatus.ALL), allow_none=True)
    source = fields.Str(load_default=None, validate=validate.OneOf(JobSource.ALL), allow_none=True)
    date_from = fields.DateTime(load_default=None, allow_none=True)
    date_to = fields.DateTime(load_default=None, allow_none=True)
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    limit = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))

    # New filters
    sort_by = fields.Str(
        load_default="recent",
        validate=validate.OneOf(["recent", "relevant"]),
        allow_none=True,
    )
    date_posted = fields.Str(
        load_default=None,
        validate=validate.OneOf(["any", "past_week", "past_24h"]),
        allow_none=True,
    )
    experience = fields.Str(load_default=None, allow_none=True)   # comma-sep list
    company = fields.Str(load_default=None, allow_none=True)
    job_type = fields.Str(load_default=None, allow_none=True)     # comma-sep list
    remote = fields.Str(load_default=None, allow_none=True)       # comma-sep list
    easy_apply = fields.Bool(load_default=None, allow_none=True)
    location = fields.Str(load_default=None, allow_none=True)
    industry = fields.Str(load_default=None, allow_none=True)     # comma-sep list
    job_function = fields.Str(load_default=None, allow_none=True) # comma-sep list
    min_score = fields.Int(load_default=None, allow_none=True, validate=validate.Range(min=0, max=100))

    @validates("date_from")
    def validate_date_from(self, value: datetime | None) -> datetime | None:
        return value

    @validates("date_to")
    def validate_date_to(self, value: datetime | None) -> datetime | None:
        return value


class ApplicationStatsSchema(Schema):
    """Serialises aggregated application statistics."""

    total = fields.Int(dump_default=0)
    applied = fields.Int(dump_default=0)
    pending = fields.Int(dump_default=0)
    approved = fields.Int(dump_default=0)
    rejected = fields.Int(dump_default=0)
    failed = fields.Int(dump_default=0)
    success_rate = fields.Float(dump_default=0.0)
    by_source = fields.Dict(keys=fields.Str(), values=fields.Int(), dump_default={})
