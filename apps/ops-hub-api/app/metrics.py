"""Prometheus metrics (RED method: Rate, Errors, Duration) + in-process aggregates for the public summary."""

from __future__ import annotations

import threading

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from .config import APP_NAME, APP_VERSION

HTTP_REQUESTS = Counter(
    "opshub_http_requests_total",
    "HTTP requests handled, by method, route template and status code.",
    ["method", "route", "status"],
)
HTTP_LATENCY = Histogram(
    "opshub_http_request_duration_seconds",
    "HTTP request latency in seconds, by method and route template.",
    ["method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)
RAG_QUERIES = Counter(
    "opshub_rag_queries_total",
    "RAG queries by retrieval mode and outcome (answered | no_context | injection_blocked).",
    ["mode", "outcome"],
)
RAG_LATENCY = Histogram(
    "opshub_rag_query_duration_seconds",
    "End-to-end RAG query latency (retrieval + answer generation) in seconds.",
    ["mode"],
    buckets=(0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)
WEBHOOK_EVENTS = Counter(
    "opshub_webhook_events_total",
    "Webhook events by outcome (processed | deduplicated | rejected | dlq | replayed).",
    ["outcome"],
)
DLQ_PENDING = Gauge("opshub_dlq_pending", "Webhook deliveries currently parked in the dead-letter queue.")
DB_UP = Gauge("opshub_db_up", "1 when PostgreSQL is reachable and migrated, else 0.")
BUILD_INFO = Gauge("opshub_build_info", "Build information.", ["version", "service"])
BUILD_INFO.labels(version=APP_VERSION, service=APP_NAME).set(1)

for _outcome in ("processed", "deduplicated", "rejected", "dlq", "replayed"):
    WEBHOOK_EVENTS.labels(outcome=_outcome)


class _Aggregates:
    """Cheap process-local aggregates so the public summary never has to parse /metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.total_requests = 0
        self.rag_queries = 0
        self.rag_latency_ms_sum = 0.0
        self.webhooks: dict[str, int] = {}

    def record_request(self) -> None:
        with self._lock:
            self.total_requests += 1

    def record_rag(self, latency_ms: float) -> None:
        with self._lock:
            self.rag_queries += 1
            self.rag_latency_ms_sum += latency_ms

    def record_webhook(self, outcome: str) -> None:
        with self._lock:
            self.webhooks[outcome] = self.webhooks.get(outcome, 0) + 1

    @property
    def avg_rag_latency_ms(self) -> float:
        with self._lock:
            return round(self.rag_latency_ms_sum / self.rag_queries, 3) if self.rag_queries else 0.0


aggregates = _Aggregates()


def observe_rag(mode: str, outcome: str, latency_ms: float) -> None:
    RAG_QUERIES.labels(mode=mode, outcome=outcome).inc()
    RAG_LATENCY.labels(mode=mode).observe(latency_ms / 1000)
    aggregates.record_rag(latency_ms)


def observe_webhook(outcome: str) -> None:
    WEBHOOK_EVENTS.labels(outcome=outcome).inc()
    aggregates.record_webhook(outcome)


def render_latest() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
