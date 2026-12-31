"""Initial ops-hub schema: pgvector knowledge base, webhook deliveries (idempotency + DLQ), automation runs.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-31 12:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TSV_EXPRESSION = (
    "setweight(to_tsvector('simple', coalesce(section, '')), 'A') || "
    "setweight(to_tsvector('simple', coalesce(keywords, '')), 'A') || "
    "setweight(to_tsvector('simple', coalesce(content, '')), 'B')"
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("section", sa.Text(), nullable=False),
        sa.Column("lang", sa.String(2), nullable=False),
        sa.Column("tags", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("keywords", sa.Text(), nullable=False, server_default=sa.text("''")),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("search_vector", postgresql.TSVECTOR(), sa.Computed(TSV_EXPRESSION, persisted=True)),
        sa.Column("embedding", Vector(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("lang IN ('da', 'en')", name="ck_knowledge_chunks_lang"),
    )
    op.create_index("idx_knowledge_chunks_tsv", "knowledge_chunks", ["search_vector"], postgresql_using="gin")
    # HNSW index for cosine distance (`<=>`). pgvector >= 0.5 ships HNSW.
    op.execute(
        "CREATE INDEX idx_knowledge_chunks_embedding_hnsw ON knowledge_chunks "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )

    op.create_table(
        "webhook_deliveries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("idempotency_key", sa.Text(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("source_system", sa.Text(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("signature_valid", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("duplicate_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("replayed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("idempotency_key", name="uq_webhook_deliveries_idempotency_key"),
        sa.CheckConstraint("status IN ('processed', 'dlq', 'replayed')", name="ck_webhook_deliveries_status"),
        sa.CheckConstraint("attempt_count >= 1", name="ck_webhook_deliveries_attempts"),
        sa.CheckConstraint(
            "char_length(idempotency_key) BETWEEN 1 AND 128", name="ck_webhook_deliveries_key_len"
        ),
    )
    op.create_index(
        "idx_webhook_deliveries_status_created",
        "webhook_deliveries",
        ["status", sa.text("created_at DESC")],
    )

    op.create_table(
        "automation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("workflow", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("duration_ms", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("summary", sa.Text(), nullable=False, server_default=sa.text("''")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('succeeded', 'flagged', 'failed')", name="ck_automation_runs_status"),
        sa.CheckConstraint("duration_ms >= 0", name="ck_automation_runs_duration"),
    )
    op.create_index("idx_automation_runs_created", "automation_runs", [sa.text("created_at DESC")])


def downgrade() -> None:
    op.drop_index("idx_automation_runs_created", table_name="automation_runs")
    op.drop_table("automation_runs")
    op.drop_index("idx_webhook_deliveries_status_created", table_name="webhook_deliveries")
    op.drop_table("webhook_deliveries")
    op.execute("DROP INDEX IF EXISTS idx_knowledge_chunks_embedding_hnsw")
    op.drop_index("idx_knowledge_chunks_tsv", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
    # The `vector` extension is intentionally left installed (it may be shared by other schemas).
