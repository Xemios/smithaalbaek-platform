"""OpenTelemetry tracing + structured JSON logging.

- With `OTEL_EXPORTER_OTLP_ENDPOINT` set, spans are batched to an OTLP/HTTP collector.
- Otherwise spans go to a bounded in-memory ring buffer (no network, no unbounded growth,
  zero startup errors) which the test-suite inspects.
- Every log line is one JSON object carrying `request_id` and the active `trace_id`.
"""

from __future__ import annotations

import contextvars
import json
import logging
import sys
import threading
from collections import deque
from collections.abc import Sequence
from datetime import UTC, datetime

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, SpanExporter, SpanExportResult

from .config import APP_NAME, APP_VERSION, get_settings

request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)


class RingBufferSpanExporter(SpanExporter):
    """Keeps the most recent finished spans in memory (bounded)."""

    def __init__(self, maxlen: int = 512) -> None:
        self._spans: deque[ReadableSpan] = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        with self._lock:
            self._spans.extend(spans)
        return SpanExportResult.SUCCESS

    def get_finished_spans(self) -> list[ReadableSpan]:
        with self._lock:
            return list(self._spans)

    def clear(self) -> None:
        with self._lock:
            self._spans.clear()

    def shutdown(self) -> None:  # pragma: no cover - nothing to release
        return None


span_buffer = RingBufferSpanExporter()
_provider: TracerProvider | None = None


def setup_tracing() -> TracerProvider:
    global _provider
    if _provider is not None:
        return _provider
    settings = get_settings()
    resource = Resource.create(
        {"service.name": APP_NAME, "service.version": APP_VERSION, "deployment.environment": "sandbox"}
    )
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(SimpleSpanProcessor(span_buffer))
    if settings.otel_endpoint:
        try:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

            endpoint = settings.otel_endpoint.rstrip("/")
            if not endpoint.endswith("/v1/traces"):
                endpoint += "/v1/traces"
            provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, timeout=5)))
        except Exception as exc:
            logging.getLogger("ops_hub.telemetry").warning("OTLP exporter disabled", extra={"error": str(exc)})
    trace.set_tracer_provider(provider)
    _provider = provider
    return provider


def get_tracer() -> trace.Tracer:
    provider = _provider if _provider is not None else setup_tracing()
    return provider.get_tracer("ops_hub")


def current_trace_id() -> str | None:
    ctx = trace.get_current_span().get_span_context()
    if ctx and ctx.is_valid:
        return format(ctx.trace_id, "032x")
    return None


_RESERVED = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
            "service": APP_NAME,
        }
        rid = request_id_var.get()
        if rid:
            entry["request_id"] = rid
        tid = current_trace_id()
        if tid:
            entry["trace_id"] = tid
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                entry[key] = value
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str, ensure_ascii=False)


def setup_logging() -> None:
    settings = get_settings()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level)
    for name in ("uvicorn", "uvicorn.error"):
        lg = logging.getLogger(name)
        lg.handlers = []
        lg.propagate = True
    # Access logs are emitted by our own middleware (with request_id + trace_id).
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("alembic").setLevel(logging.WARNING)
