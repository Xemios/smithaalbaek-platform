"""Telemetry summary: database facts, sibling-service probes, metrics and recent automation runs."""

from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime

import httpx
from sqlalchemy import func, select, text

from . import db
from .config import get_settings
from .metrics import DLQ_PENDING, aggregates
from .models import AutomationRun, KnowledgeChunk, WebhookDelivery
from .telemetry import get_tracer

PROBE_TIMEOUT_SECONDS = 2.0
PROBE_CACHE_SECONDS = 10.0
_probe_cache: dict = {"at": 0.0, "results": None}
_probe_lock = asyncio.Lock()


async def _probe(client: httpx.AsyncClient, name: str, probe_url: str, display_url: str) -> dict:
    """Probe the internal health URL but only ever report the public display URL (no Docker topology leak)."""
    start = time.perf_counter()
    try:
        resp = await client.get(probe_url)
        latency = round((time.perf_counter() - start) * 1000, 2)
        status = "ok" if resp.status_code == 200 else "degraded"
        return {"name": name, "url": display_url, "status": status, "latency_ms": latency}
    except Exception:
        return {"name": name, "url": display_url, "status": "unreachable", "latency_ms": None}


async def probe_services() -> list[dict]:
    settings = get_settings()
    async with _probe_lock:
        now = time.monotonic()
        if _probe_cache["results"] is not None and now - _probe_cache["at"] < PROBE_CACHE_SECONDS:
            return _probe_cache["results"]
        async with httpx.AsyncClient(timeout=PROBE_TIMEOUT_SECONDS, follow_redirects=False) as client:
            results = list(
                await asyncio.gather(
                    _probe(client, "faktura-auditor", settings.faktura_url, settings.faktura_public_url),
                    _probe(client, "ordre-parser", settings.ordre_url, settings.ordre_public_url),
                )
            )
        _probe_cache.update(at=now, results=results)
        return results


def database_snapshot() -> dict:
    snapshot = {
        "database": {
            "engine": "PostgreSQL",
            "version": "unavailable",
            "pgvector_enabled": False,
            "pgvector_version": None,
            "schema_revision": "unknown",
            "status": "degraded",
            "tables": {"knowledge_chunks": 0, "webhook_deliveries": 0, "automation_runs": 0},
        },
        "db_metrics": None,
        "recent_runs": [],
        "self_latency_ms": None,
    }
    if not db.db_available():
        return snapshot
    start = time.perf_counter()
    try:
        with get_tracer().start_as_current_span("db.query.telemetry_snapshot"), db.session_scope() as session:
            version = session.execute(text("SHOW server_version")).scalar() or "unknown"
            pgv = session.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")).scalar()
            revision = session.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()
            tables = {
                "knowledge_chunks": session.scalar(select(func.count()).select_from(KnowledgeChunk)) or 0,
                "webhook_deliveries": session.scalar(select(func.count()).select_from(WebhookDelivery)) or 0,
                "automation_runs": session.scalar(select(func.count()).select_from(AutomationRun)) or 0,
            }
            counts = dict(session.execute(select(WebhookDelivery.status, func.count()).group_by(WebhookDelivery.status)).all())
            dedup = session.scalar(select(func.coalesce(func.sum(WebhookDelivery.duplicate_count), 0))) or 0
            runs = session.scalars(select(AutomationRun).order_by(AutomationRun.created_at.desc(), AutomationRun.id).limit(10)).all()
            snapshot["database"] = {
                "engine": "PostgreSQL",
                "version": str(version).split(" ")[0],
                "pgvector_enabled": pgv is not None,
                "pgvector_version": pgv,
                "schema_revision": revision or "unknown",
                "status": "ok",
                "tables": tables,
            }
            snapshot["db_metrics"] = {
                "processed": counts.get("processed", 0) + counts.get("replayed", 0),
                "deduplicated": int(dedup),
                "dlq": counts.get("dlq", 0),
                "replayed": counts.get("replayed", 0),
            }
            DLQ_PENDING.set(counts.get("dlq", 0))
            snapshot["recent_runs"] = [
                {
                    "id": str(r.id),
                    "workflow": r.workflow,
                    "status": r.status,
                    "duration_ms": round(r.duration_ms, 2),
                    "summary": r.summary,
                    "created_at": r.created_at.isoformat(),
                }
                for r in runs
            ]
        snapshot["self_latency_ms"] = round((time.perf_counter() - start) * 1000, 2)
    except Exception:
        db.state.ready = False
    return snapshot


async def build_summary() -> dict:
    snapshot, probes = await asyncio.gather(asyncio.to_thread(database_snapshot), probe_services())
    db_ok = snapshot["database"]["status"] == "ok"
    services = [
        *probes,
        {
            "name": "ops-hub-api",
            "url": get_settings().hub_public_url,
            "status": "ok" if db_ok else "degraded",
            "latency_ms": snapshot["self_latency_ms"],
        },
    ]
    dbm = snapshot["db_metrics"]
    wh = aggregates.webhooks
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "database": snapshot["database"],
        "services": services,
        "metrics": {
            "total_requests": aggregates.total_requests,
            "rag_queries_total": aggregates.rag_queries,
            "webhooks_processed_total": dbm["processed"] if dbm else wh.get("processed", 0) + wh.get("replayed", 0),
            "webhooks_deduplicated_total": dbm["deduplicated"] if dbm else wh.get("deduplicated", 0),
            "dlq_pending_count": dbm["dlq"] if dbm else 0,
            "dlq_replayed_total": dbm["replayed"] if dbm else wh.get("replayed", 0),
            "avg_rag_latency_ms": aggregates.avg_rag_latency_ms,
        },
        "recent_runs": snapshot["recent_runs"],
    }
