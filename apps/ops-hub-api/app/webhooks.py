"""Signed webhook ingestion: HMAC-SHA256 verification, DB-backed idempotency, DLQ and replay."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from . import db
from .metrics import DLQ_PENDING, observe_webhook
from .models import AutomationRun, WebhookDelivery
from .seed import prune
from .telemetry import get_tracer

logger = logging.getLogger("ops_hub.webhooks")

SIMULATED_FAILURE_ERROR = "Simulated downstream ERP 503 Service Unavailable"
SIGNATURE_PREFIX = "sha256="


def canonical_json(body: dict) -> str:
    """Deterministic JSON (sorted keys, no whitespace) — what the sender signs byte-for-byte."""
    return json.dumps(body, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def sign(body: bytes, secret: str) -> str:
    return SIGNATURE_PREFIX + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, header_value: str | None, secret: str) -> bool:
    """Constant-time comparison over the *raw* request bytes (never re-serialised JSON)."""
    if not header_value or not header_value.startswith(SIGNATURE_PREFIX):
        return False
    expected = sign(raw_body, secret)
    return hmac.compare_digest(expected.encode("ascii"), header_value.strip().encode("ascii", errors="replace"))


def serialize_delivery(d: WebhookDelivery) -> dict:
    return {
        "id": str(d.id),
        "idempotency_key": d.idempotency_key,
        "event_type": d.event_type,
        "source_system": d.source_system,
        "payload": d.payload,
        "signature_valid": d.signature_valid,
        "status": d.status,
        "attempt_count": d.attempt_count,
        "duplicate_count": d.duplicate_count,
        "last_error": d.last_error,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "replayed_at": d.replayed_at.isoformat() if d.replayed_at else None,
    }


def _log_run(session, workflow: str, status: str, duration_ms: float, summary: str) -> None:
    session.add(
        AutomationRun(
            id=uuid.uuid4(),
            workflow=workflow[:120],
            status=status,
            duration_ms=round(max(duration_ms, 0.0), 3),
            summary=summary[:500],
        )
    )


def refresh_dlq_gauge(session) -> int:
    pending = session.scalar(select(func.count()).select_from(WebhookDelivery).where(WebhookDelivery.status == "dlq")) or 0
    DLQ_PENDING.set(pending)
    return pending


def _deduplicate(key: str, started: float) -> tuple[int, dict]:
    with db.session_scope() as session:
        original = session.scalar(select(WebhookDelivery).where(WebhookDelivery.idempotency_key == key).with_for_update())
        if original is None:  # pruned by the row cap between lookup and lock — extremely unlikely
            observe_webhook("deduplicated")
            return 200, {"status": "deduplicated", "idempotency_key": key, "original_delivery_id": None, "delivery": None}
        original.duplicate_count += 1
        _log_run(
            session,
            f"webhook.{original.event_type}",
            "flagged",
            (time.perf_counter() - started) * 1000,
            f"Duplicate delivery suppressed for idempotency key {key} (original {original.id})",
        )
        session.flush()
        body = {
            "status": "deduplicated",
            "idempotency_key": key,
            "original_delivery_id": str(original.id),
            "delivery": serialize_delivery(original),
        }
    observe_webhook("deduplicated")
    return 200, body


def ingest(
    *,
    raw_body: bytes,
    idempotency_key: str,
    event_type: str,
    source_system: str,
    payload: dict,
    simulate_failure: bool,
) -> tuple[int, dict]:
    """Persist a verified delivery. Returns (http_status, body). Signature is checked by the caller."""
    tracer = get_tracer()
    started = time.perf_counter()
    with tracer.start_as_current_span("webhook.ingest") as span:
        span.set_attribute("webhook.event_type", event_type)
        span.set_attribute("webhook.simulate_failure", simulate_failure)

        with tracer.start_as_current_span("db.query.idempotency_lookup"), db.session_scope() as session:
            exists = session.scalar(
                select(WebhookDelivery.id).where(WebhookDelivery.idempotency_key == idempotency_key)
            )
        if exists is not None:
            span.set_attribute("webhook.outcome", "deduplicated")
            return _deduplicate(idempotency_key, started)

        status = "dlq" if simulate_failure else "processed"
        try:
            with tracer.start_as_current_span("db.query.insert_delivery"), db.session_scope() as session:
                delivery = WebhookDelivery(
                    id=uuid.uuid4(),
                    idempotency_key=idempotency_key,
                    event_type=event_type,
                    source_system=source_system,
                    payload=payload,
                    signature_valid=True,
                    status=status,
                    attempt_count=1,
                    last_error=SIMULATED_FAILURE_ERROR if simulate_failure else None,
                )
                session.add(delivery)
                session.flush()  # raises IntegrityError on a concurrent duplicate (UNIQUE constraint)
                duration = (time.perf_counter() - started) * 1000
                if simulate_failure:
                    _log_run(session, f"webhook.{event_type}", "failed", duration,
                             f"Delivery {idempotency_key} moved to DLQ: {SIMULATED_FAILURE_ERROR}")
                else:
                    _log_run(session, f"webhook.{event_type}", "succeeded", duration,
                             f"Delivery {idempotency_key} from {source_system} processed ({len(raw_body)} bytes, HMAC verified)")
                session.flush()
                prune(session)
                refresh_dlq_gauge(session)
                session.refresh(delivery)
                body = serialize_delivery(delivery)
        except IntegrityError:
            # Lost a race against a concurrent request with the same key: the UNIQUE constraint is the
            # source of truth, so answer exactly like a sequential duplicate.
            logger.info("idempotency race resolved by UNIQUE constraint", extra={"idempotency_key": idempotency_key})
            span.set_attribute("webhook.outcome", "deduplicated")
            return _deduplicate(idempotency_key, started)

        span.set_attribute("webhook.outcome", status)
        observe_webhook(status)
        logger.info("webhook stored", extra={"idempotency_key": idempotency_key, "status": status, "event_type": event_type})
        return (202 if simulate_failure else 201), {
            "status": status,
            "idempotency_key": idempotency_key,
            "delivery_id": body["id"],
            "delivery": body,
        }


class ReplayError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def replay(delivery_id: str) -> dict:
    tracer = get_tracer()
    started = time.perf_counter()
    try:
        did = uuid.UUID(delivery_id)
    except ValueError as exc:
        raise ReplayError(404, "Delivery not found") from exc
    with tracer.start_as_current_span("webhook.replay") as span:
        span.set_attribute("webhook.delivery_id", delivery_id)
        with db.session_scope() as session:
            delivery = session.scalar(select(WebhookDelivery).where(WebhookDelivery.id == did).with_for_update())
            if delivery is None:
                raise ReplayError(404, "Delivery not found")
            if delivery.status != "dlq":
                raise ReplayError(409, f"Delivery is '{delivery.status}', only 'dlq' deliveries can be replayed")
            delivery.attempt_count += 1
            delivery.status = "replayed"
            delivery.replayed_at = datetime.now(UTC)
            delivery.last_error = None
            _log_run(
                session,
                f"webhook.{delivery.event_type}.replay",
                "succeeded",
                (time.perf_counter() - started) * 1000,
                f"Replayed DLQ delivery {delivery.idempotency_key} (attempt {delivery.attempt_count}) to downstream ERP",
            )
            session.flush()
            prune(session)
            refresh_dlq_gauge(session)
            body = serialize_delivery(delivery)
    observe_webhook("replayed")
    return body


def list_deliveries(limit: int = 50) -> dict:
    with get_tracer().start_as_current_span("db.query.list_deliveries"), db.session_scope() as session:
        counts = dict(
            session.execute(select(WebhookDelivery.status, func.count()).group_by(WebhookDelivery.status)).all()
        )
        dedup = session.scalar(select(func.coalesce(func.sum(WebhookDelivery.duplicate_count), 0))) or 0
        rows = session.scalars(
            select(WebhookDelivery).order_by(WebhookDelivery.created_at.desc(), WebhookDelivery.id.desc()).limit(limit)
        ).all()
        DLQ_PENDING.set(counts.get("dlq", 0))
        return {
            "summary": {
                "total": sum(counts.values()),
                "processed": counts.get("processed", 0),
                "deduplicated": int(dedup),
                "dlq": counts.get("dlq", 0),
                "replayed": counts.get("replayed", 0),
            },
            "deliveries": [serialize_delivery(d) for d in rows],
        }
