"""ops-hub-api — FastAPI application entrypoint."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response
from opentelemetry.trace import Status, StatusCode
from pydantic import ValidationError

from . import db, rag, summary, webhooks
from .blueprints import get_blueprint, list_blueprints
from .config import APP_NAME, APP_VERSION, SANDBOX_SECRET_HINT, get_settings
from .metrics import DB_UP, HTTP_LATENCY, HTTP_REQUESTS, aggregates, observe_webhook, render_latest
from .ratelimit import is_rate_limited_path, rate_limiter
from .schemas import IDEMPOTENCY_KEY_PATTERN, IngestBody, RagQueryRequest, SignDemoRequest
from .telemetry import get_tracer, request_id_var, setup_logging, setup_tracing

logger = logging.getLogger("ops_hub.api")
access_logger = logging.getLogger("ops_hub.access")

REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")
IDEMPOTENCY_KEY_RE = re.compile(IDEMPOTENCY_KEY_PATTERN)
EVALS_CACHE_SECONDS = 60.0
_evals_cache: dict = {"at": 0.0, "report": None, "backend": None}
_evals_lock = threading.Lock()


def _background_db_init(attempts: int = 24, delay: float = 5.0) -> None:
    for _ in range(attempts):
        time.sleep(delay)
        if db.initialize(force=True):
            DB_UP.set(1)
            return


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    setup_tracing()
    settings = get_settings()
    if settings.using_sandbox_secret:
        logger.warning("WEBHOOK_HMAC_SECRET not set — using the public sandbox demo secret (synthetic data only)")
    if settings.database_url:
        ok = await asyncio.to_thread(db.initialize, True)
        DB_UP.set(1 if ok else 0)
        if not ok:
            threading.Thread(target=_background_db_init, name="db-init-retry", daemon=True).start()
    else:
        DB_UP.set(0)
        logger.warning("DATABASE_URL not set — running in degraded in-memory mode")
    logger.info("ops-hub-api started", extra={"version": APP_VERSION, "database_ready": db.state.ready})
    yield
    if db.state.engine is not None:
        db.state.engine.dispose()


class BodySizeLimitMiddleware:
    """Pure-ASGI request-size guard that also covers chunked bodies without Content-Length.

    Content-Length over the cap is rejected up front by the observability middleware; here every
    received chunk is counted and an HTTPException(413) is raised from inside `receive`, which
    FastAPI's exception handling turns into a clean 413 JSON response for every route.
    """

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = get_settings().max_body_bytes
        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(status_code=413, detail=f"Request body exceeds {limit} bytes")
            return message

        await self.app(scope, limited_receive, send)


app = FastAPI(
    title="ops-hub-api — Operations, Hybrid RAG & Webhook Hub",
    description=(
        "PostgreSQL 16 + pgvector hybrid RAG (tsvector ⊕ cosine, RRF k=60) with an eval harness, "
        "HMAC-SHA256 signed webhooks with DB-backed idempotency, DLQ and replay, Prometheus metrics, "
        "OpenTelemetry tracing and Power Automate / Make / n8n blueprints. Synthetic demo data only."
    ),
    version=APP_VERSION,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


app.add_middleware(BodySizeLimitMiddleware)  # inner; the observability middleware below wraps it


# --------------------------------------------------------------------------------------------
# Middleware: request id, body-size guard, tracing, metrics, access log, security headers
# --------------------------------------------------------------------------------------------
@app.middleware("http")
async def observability_and_security(request: Request, call_next):
    settings = get_settings()
    incoming = request.headers.get("x-request-id", "")
    request_id = incoming if REQUEST_ID_RE.match(incoming) else str(uuid.uuid4())
    token = request_id_var.set(request_id)
    start = time.perf_counter()
    tracer = get_tracer()
    method = request.method
    status_code = 500
    route_label = "unmatched"
    try:
        with tracer.start_as_current_span(f"HTTP {method}") as span:
            span.set_attribute("http.request.method", method)
            span.set_attribute("url.path", request.url.path)
            span.set_attribute("http.request_id", request_id)
            content_length = request.headers.get("content-length")
            client_ip = request.client.host if request.client else "unknown"
            if is_rate_limited_path(request.url.path):
                allowed, retry_after = rate_limiter.check(client_ip, settings.rate_limit_per_minute)
            else:
                allowed, retry_after = True, 0
            if not allowed:
                response = JSONResponse(
                    status_code=429,
                    content={"detail": f"Rate limit exceeded ({settings.rate_limit_per_minute} requests/minute). Try again shortly."},
                    headers={"Retry-After": str(retry_after)},
                )
            elif content_length and content_length.isdigit() and int(content_length) > settings.max_body_bytes:
                response = JSONResponse(status_code=413, content={"detail": f"Request body exceeds {settings.max_body_bytes} bytes"})
            else:
                try:
                    response = await call_next(request)
                except Exception:
                    logger.exception("unhandled error")
                    response = JSONResponse(status_code=500, content={"detail": "Internal server error", "request_id": request_id})
            status_code = response.status_code
            route = request.scope.get("route")
            route_label = getattr(route, "path", None) or "unmatched"
            span.update_name(f"HTTP {method} {route_label}")
            span.set_attribute("http.route", route_label)
            span.set_attribute("http.response.status_code", status_code)
            if status_code >= 500:
                span.set_status(Status(StatusCode.ERROR))
    finally:
        duration = time.perf_counter() - start
        HTTP_REQUESTS.labels(method=method, route=route_label, status=str(status_code)).inc()
        HTTP_LATENCY.labels(method=method, route=route_label).observe(duration)
        aggregates.record_request()
        access_logger.info(
            "request",
            extra={
                "method": method,
                "path": request.url.path,
                "route": route_label,
                "status": status_code,
                "duration_ms": round(duration * 1000, 2),
                "client_ip": request.client.host if request.client else None,
            },
        )
        request_id_var.reset(token)

    path = request.url.path
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
        )
    else:
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'self'; base-uri 'none'"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def _require_db() -> None:
    if not db.db_available():
        raise HTTPException(status_code=503, detail="Database unavailable (degraded mode) — webhook storage is paused")


# --------------------------------------------------------------------------------------------
# Health & metrics
# --------------------------------------------------------------------------------------------
@app.api_route("/health", methods=["GET", "HEAD"])
@app.api_route("/api/health", methods=["GET", "HEAD"])
def health():
    ok = False
    if db.get_engine() is not None:
        ok = db.db_available() and db.ping()[0]
    DB_UP.set(1 if ok else 0)
    return {
        "status": "ok",
        "service": APP_NAME,
        "database": "ok" if ok else "degraded",
        "pgvector": bool(ok and db.state.pgvector),
        "version": APP_VERSION,
    }


@app.get("/metrics", include_in_schema=False)
def metrics():
    payload, content_type = render_latest()
    return Response(content=payload, media_type=content_type)


@app.get("/api/telemetry/summary")
async def telemetry_summary():
    return await summary.build_summary()


# --------------------------------------------------------------------------------------------
# Hybrid RAG
# --------------------------------------------------------------------------------------------
@app.post("/api/rag/query")
def rag_query(body: RagQueryRequest):
    return rag.answer_query(body.query, mode=body.mode, top_k=body.top_k)


@app.get("/api/rag/evals")
def rag_evals():
    from evals.benchmark import run_benchmark

    backend = "postgresql" if db.db_available() else "in-memory-fallback"
    with _evals_lock:
        now = time.monotonic()
        cached = _evals_cache["report"]
        if cached is None or _evals_cache["backend"] != backend or now - _evals_cache["at"] > EVALS_CACHE_SECONDS:
            with get_tracer().start_as_current_span("rag.eval_harness") as span:
                report = run_benchmark()
                span.set_attribute("rag.eval.precision_at_3", report["precision_at_3"])
                span.set_attribute("rag.eval.mrr", report["mrr"])
            _evals_cache.update(at=now, report=report, backend=backend)
        report = dict(_evals_cache["report"])
    report["retrieval_backend"] = backend
    return report


# --------------------------------------------------------------------------------------------
# Webhooks
# --------------------------------------------------------------------------------------------
@app.get("/api/webhooks/deliveries")
def webhook_deliveries():
    _require_db()
    return webhooks.list_deliveries(limit=50)


@app.post("/api/webhooks/sign-demo")
def webhook_sign_demo(body: SignDemoRequest):
    settings = get_settings()
    if not settings.demo_signer_enabled:
        # A public endpoint that signs with a real secret would let anyone forge valid webhooks.
        raise HTTPException(
            status_code=403,
            detail="Demo signer is disabled because a private WEBHOOK_HMAC_SECRET is configured (set ALLOW_DEMO_SIGNER=true to override)",
        )
    canonical = webhooks.canonical_json(
        {
            "event_type": body.event_type,
            "idempotency_key": body.idempotency_key,
            "source_system": body.source_system,
            "payload": body.payload,
        }
    )
    if len(canonical.encode("utf-8")) > settings.max_body_bytes:
        raise HTTPException(status_code=413, detail="Payload too large to sign")
    signature = webhooks.sign(canonical.encode("utf-8"), settings.webhook_hmac_secret)
    return {
        "canonical_body": canonical,
        "signature_header": signature,
        "secret_hint": SANDBOX_SECRET_HINT if settings.using_sandbox_secret else "configured via WEBHOOK_HMAC_SECRET (not disclosed)",
        "headers": {"X-Hub-Signature-256": signature, "X-Idempotency-Key": body.idempotency_key},
    }


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


@app.post("/api/webhooks/ingest")
async def webhook_ingest(request: Request):
    settings = get_settings()
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > settings.max_body_bytes:
            return JSONResponse(status_code=413, content={"detail": f"Request body exceeds {settings.max_body_bytes} bytes"})
    raw_body = bytes(raw)

    with get_tracer().start_as_current_span("webhook.verify_signature") as span:
        valid = webhooks.verify_signature(raw_body, request.headers.get("x-hub-signature-256"), settings.webhook_hmac_secret)
        span.set_attribute("webhook.signature_valid", valid)
    if not valid:
        observe_webhook("rejected")
        logger.warning("webhook rejected: invalid HMAC signature")
        return JSONResponse(status_code=401, content={"status": "rejected", "detail": "Invalid or missing X-Hub-Signature-256 HMAC signature"})

    key = (request.headers.get("x-idempotency-key") or "").strip()
    if not IDEMPOTENCY_KEY_RE.match(key):
        return JSONResponse(status_code=400, content={"detail": "X-Idempotency-Key header is required (1-128 visible ASCII characters)"})

    try:
        parsed = json.loads(raw_body)
    except ValueError:
        return JSONResponse(status_code=422, content={"detail": "Body must be valid UTF-8 JSON"})
    if not isinstance(parsed, dict):
        return JSONResponse(status_code=422, content={"detail": "Body must be a JSON object"})
    try:
        body = IngestBody.model_validate(parsed)
    except ValidationError as exc:
        return JSONResponse(status_code=422, content={"detail": exc.errors(include_url=False, include_context=False)})

    await run_in_threadpool(_require_db)
    status_code, payload = await run_in_threadpool(
        lambda: webhooks.ingest(
            raw_body=raw_body,
            idempotency_key=key,
            event_type=body.event_type,
            source_system=body.source_system,
            payload=body.payload,
            simulate_failure=_truthy(request.headers.get("x-simulate-downstream-failure")),
        )
    )
    return JSONResponse(status_code=status_code, content=payload)


@app.post("/api/webhooks/deliveries/{delivery_id}/replay")
def webhook_replay(delivery_id: str):
    _require_db()
    try:
        return webhooks.replay(delivery_id)
    except webhooks.ReplayError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


# --------------------------------------------------------------------------------------------
# Blueprints
# --------------------------------------------------------------------------------------------
@app.get("/api/blueprints")
def blueprints_index():
    return {"blueprints": list_blueprints()}


@app.get("/api/blueprints/{platform}")
def blueprint_detail(platform: str):
    bp = get_blueprint(platform)
    if bp is None:
        raise HTTPException(status_code=404, detail="Unknown platform — use power-automate, make or n8n")
    return bp
