"""Idempotent seeding + row-cap pruning (keeps the public sandbox from ever filling the disk)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from .config import get_settings
from .embeddings import embed_many
from .knowledge import KNOWLEDGE_CHUNKS, chunk_embedding_text
from .models import AutomationRun, KnowledgeChunk, WebhookDelivery

SEED_NAMESPACE = uuid.UUID("6f1c2a52-5d1e-4c0e-9a51-0b3d8f1a7c11")


def _seed_uuid(name: str) -> uuid.UUID:
    return uuid.uuid5(SEED_NAMESPACE, name)


def seed_knowledge(session: Session) -> int:
    """Upsert all runbook chunks. Re-running is safe and keeps content/embeddings in sync with code."""
    vectors = embed_many([chunk_embedding_text(chunk) for chunk in KNOWLEDGE_CHUNKS])
    rows = []
    for chunk, vector in zip(KNOWLEDGE_CHUNKS, vectors, strict=True):
        rows.append(
            {
                "id": chunk["id"],
                "source": chunk["source"],
                "section": chunk["section"],
                "lang": chunk["lang"],
                "tags": chunk["tags"],
                "keywords": chunk["keywords"],
                "content": chunk["content"],
                "embedding": vector,
            }
        )
    stmt = pg_insert(KnowledgeChunk).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[KnowledgeChunk.id],
        set_={
            "source": stmt.excluded.source,
            "section": stmt.excluded.section,
            "lang": stmt.excluded.lang,
            "tags": stmt.excluded.tags,
            "keywords": stmt.excluded.keywords,
            "content": stmt.excluded.content,
            "embedding": stmt.excluded.embedding,
        },
    )
    session.execute(stmt)
    # Remove chunks that no longer exist in the checked-in knowledge base.
    session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.id.not_in([c["id"] for c in KNOWLEDGE_CHUNKS])))
    return len(rows)


SEED_DLQ_DEMO_SUMMARY = (
    "Seeded DLQ demo failure: Delivery seed-economic-INV-2026-0419-dlq moved to DLQ (simulated downstream ERP 503)"
)
LEGACY_DLQ_DEMO_SUMMARY = (
    "Delivery seed-economic-INV-2026-0419-dlq moved to DLQ: Simulated downstream ERP 503 Service Unavailable"
)

SEED_DELIVERIES = [
    {
        "key": "seed-economic-INV-2026-0412",
        "event_type": "economic.invoice.audited",
        "source_system": "faktura-auditor",
        "payload": {"invoice_number": "INV-2026-0412", "supplier": "Nordisk VVS Engros A/S (fiktiv)", "status": "approved", "payable_amount_dkk": "18437.50"},
        "status": "processed",
        "duplicate_count": 1,
        "minutes_ago": 95,
    },
    {
        "key": "seed-shopify-order-100231",
        "event_type": "shopify.order.created",
        "source_system": "shopify",
        "payload": {"order_id": 100231, "customer": "Aarhus Byggemarked ApS (fiktiv)", "lines": 3, "total_dkk": "4210.00"},
        "status": "processed",
        "duplicate_count": 0,
        "minutes_ago": 70,
    },
    {
        "key": "seed-b2b-order-PO-88412",
        "event_type": "b2b.order.parsed",
        "source_system": "ordre-parser",
        "payload": {"po_reference": "PO-88412", "customer": "Jysk El-Installation A/S (fiktiv)", "qa_flags": ["UNIT_MISMATCH"], "erp_target": "business-central"},
        "status": "replayed",
        "duplicate_count": 0,
        "minutes_ago": 45,
    },
    {
        "key": "seed-economic-INV-2026-0419-dlq",
        "event_type": "economic.invoice.audited",
        "source_system": "faktura-auditor",
        "payload": {"invoice_number": "INV-2026-0419", "supplier": "Fyns Elgrossist A/S (fiktiv)", "status": "approved", "payable_amount_dkk": "9862.25"},
        "status": "dlq",
        "duplicate_count": 0,
        "minutes_ago": 20,
    },
]

SEED_RUNS = [
    ("faktura-auditor.oioubl-audit", "succeeded", 182.4, "OIOUBL 2.02 invoice INV-2026-0412 audited: 14 lines, 0 discrepancies, e-conomic draft prepared", 100),
    ("ordre-parser.b2b-order", "flagged", 96.7, "B2B order PO-88412 parsed: UNIT_MISMATCH on line 2 routed to human QA review", 50),
    ("webhook.economic.invoice.audited", "failed", 2003.1, SEED_DLQ_DEMO_SUMMARY, 20),
    ("rag.eval-harness", "succeeded", 41.9, "Nightly hybrid RAG benchmark: Precision@3 and MRR above 0.85, 100% injection block rate", 10),
]


def seed_operational_data(session: Session) -> None:
    now = datetime.now(UTC)
    if session.scalar(select(func.count()).select_from(WebhookDelivery)) == 0:
        for d in SEED_DELIVERIES:
            created = now - timedelta(minutes=d["minutes_ago"])
            replayed = d["status"] == "replayed"
            session.add(
                WebhookDelivery(
                    id=_seed_uuid(d["key"]),
                    idempotency_key=d["key"],
                    event_type=d["event_type"],
                    source_system=d["source_system"],
                    payload=d["payload"],
                    signature_valid=True,
                    status=d["status"],
                    attempt_count=2 if replayed else 1,
                    duplicate_count=d["duplicate_count"],
                    last_error="Simulated downstream ERP 503 Service Unavailable" if d["status"] == "dlq" else None,
                    created_at=created,
                    replayed_at=created + timedelta(minutes=6) if replayed else None,
                )
            )
    else:
        # Idempotently upgrade existing seeded demo delivery so first-time visitors see non-zero deduplication.
        session.execute(
            update(WebhookDelivery)
            .where(WebhookDelivery.idempotency_key == "seed-economic-INV-2026-0412", WebhookDelivery.duplicate_count == 0)
            .values(duplicate_count=1)
        )
    if session.scalar(select(func.count()).select_from(AutomationRun)) == 0:
        for workflow, status, duration, summary, minutes_ago in SEED_RUNS:
            session.add(
                AutomationRun(
                    id=_seed_uuid(f"run:{workflow}:{summary}"),
                    workflow=workflow,
                    status=status,
                    duration_ms=duration,
                    summary=summary,
                    created_at=now - timedelta(minutes=minutes_ago),
                )
            )
    else:
        # Idempotently relabel the legacy seeded DLQ run summary on existing live databases.
        session.execute(
            update(AutomationRun)
            .where(AutomationRun.summary == LEGACY_DLQ_DEMO_SUMMARY)
            .values(summary=SEED_DLQ_DEMO_SUMMARY)
        )


def prune(session: Session, cap: int | None = None) -> None:
    """Keep at most `cap` newest rows per operational table (public sandbox protection).

    Built with SQLAlchemy Core (no SQL string building): DELETE ... WHERE id IN (SELECT id ... OFFSET :cap).
    """
    cap = cap or get_settings().max_rows_per_table
    for model in (WebhookDelivery, AutomationRun):
        overflow = select(model.id).order_by(model.created_at.desc(), model.id.desc()).offset(cap)
        session.execute(delete(model).where(model.id.in_(overflow)))


def seed_all(session: Session) -> None:
    seed_knowledge(session)
    seed_operational_data(session)
    session.flush()
    prune(session)
