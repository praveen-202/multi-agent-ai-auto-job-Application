"""
Marshmallow schemas for agent-related requests and responses.
"""

from __future__ import annotations

from marshmallow import Schema, fields, validate


class ScoutStartSchema(Schema):
    """Validates POST /api/v1/agents/scout/start request body."""

    sources = fields.List(
        fields.Str(validate=validate.OneOf(["LINKEDIN", "NAUKRI", "INDEED"])),
        load_default=None,
        allow_none=True,
    )
    max_jobs = fields.Int(
        load_default=50,
        validate=validate.Range(min=1, max=200),
    )


class ScoutStatusSchema(Schema):
    """Serialises GET /api/v1/agents/scout/status response."""

    task_id = fields.Str(allow_none=True, dump_default=None)
    status = fields.Str(dump_default="IDLE")  # IDLE | RUNNING | SUCCESS | FAILURE
    started_at = fields.DateTime(allow_none=True, dump_default=None)
    completed_at = fields.DateTime(allow_none=True, dump_default=None)
    jobs_found = fields.Int(dump_default=0)
    error = fields.Str(allow_none=True, dump_default=None)


class DiscoveredJobSchema(Schema):
    """A single job discovered by the Scout agent."""

    job_title = fields.Str(dump_default=None)
    company = fields.Str(dump_default=None)
    job_url = fields.Str(dump_default=None)
    source = fields.Str(dump_default=None)
    match_score = fields.Int(allow_none=True, dump_default=None)
    match_reason = fields.Str(allow_none=True, dump_default=None)
    status = fields.Str(dump_default="PENDING")
    created_at = fields.DateTime(allow_none=True, dump_default=None)


class ScoutJobsResponseSchema(Schema):
    """Serialises GET /api/v1/agents/scout/jobs response."""

    jobs = fields.List(fields.Nested(DiscoveredJobSchema))
    total = fields.Int(dump_default=0)
