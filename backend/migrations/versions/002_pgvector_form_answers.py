"""002 — Enable pgvector extension and create form_answers table

Revision ID: 002_pgvector_form_answers
Revises: 001_initial_schema
Create Date: 2026-04-13
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "002_pgvector_form_answers"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # Add pending_questions JSON column to applications
    op.add_column(
        "applications",
        sa.Column("pending_questions", postgresql.JSONB, nullable=True),
    )

    # Create form_answers table
    op.create_table(
        "form_answers",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("application_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("question", sa.Text, nullable=False),
        sa.Column("answer", sa.Text, nullable=False),
        sa.Column("source", sa.String(20), nullable=False, server_default="AUTO"),
        # 384-dim vector from all-MiniLM-L6-v2
        sa.Column("embedding", sa.Text, nullable=True),  # stored via pgvector
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )

    # Use raw SQL to set the actual vector column type (pgvector DDL)
    op.execute("ALTER TABLE form_answers ALTER COLUMN embedding TYPE vector(384) USING NULL")

    op.create_index("ix_form_answers_user_id", "form_answers", ["user_id"])

    # IVFFlat index for fast similarity search (built after data exists)
    # op.execute("CREATE INDEX ON form_answers USING ivfflat (embedding vector_cosine_ops) WITH (lists = 10)")


def downgrade() -> None:
    op.drop_table("form_answers")
    op.drop_column("applications", "pending_questions")
    op.execute("DROP EXTENSION IF EXISTS vector")
