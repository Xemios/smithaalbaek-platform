"""SQLAlchemy 2.0 ORM models (typed `Mapped[]` declarative style).

The authoritative DDL lives in `alembic/versions/0001_initial.py`; these models mirror it
so application code gets type-checked attribute access.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .embeddings import EMBEDDING_DIM

TSV_EXPRESSION = (
    "setweight(to_tsvector('simple', coalesce(section, '')), 'A') || "
    "setweight(to_tsvector('simple', coalesce(keywords, '')), 'A') || "
    "setweight(to_tsvector('simple', coalesce(content, '')), 'B')"
)


class Base(DeclarativeBase):
    pass


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    section: Mapped[str] = mapped_column(Text, nullable=False)
    lang: Mapped[str] = mapped_column(String(2), nullable=False)
    tags: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    keywords: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    search_vector = mapped_column(TSVECTOR, Computed(TSV_EXPRESSION, persisted=True))
    embedding = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("lang IN ('da', 'en')", name="ck_knowledge_chunks_lang"),
        Index("idx_knowledge_chunks_tsv", "search_vector", postgresql_using="gin"),
    )


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    source_system: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"), default=1)
    duplicate_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    replayed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("status IN ('processed', 'dlq', 'replayed')", name="ck_webhook_deliveries_status"),
        CheckConstraint("attempt_count >= 1", name="ck_webhook_deliveries_attempts"),
        CheckConstraint("char_length(idempotency_key) BETWEEN 1 AND 128", name="ck_webhook_deliveries_key_len"),
        Index("idx_webhook_deliveries_status_created", "status", text("created_at DESC")),
    )


class AutomationRun(Base):
    __tablename__ = "automation_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, server_default=text("0"))
    summary: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("status IN ('succeeded', 'flagged', 'failed')", name="ck_automation_runs_status"),
        CheckConstraint("duration_ms >= 0", name="ck_automation_runs_duration"),
        Index("idx_automation_runs_created", text("created_at DESC")),
    )
