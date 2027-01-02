"""Runtime configuration — 12-factor style, everything comes from environment variables.

No production secrets are hardcoded. The only default secret is the clearly labelled
sandbox HMAC key used by the public, synthetic-data demo at hub.smithaalbaek.dk.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from functools import lru_cache

APP_NAME = "ops-hub-api"
APP_VERSION = "1.0.0"

SANDBOX_HMAC_SECRET = "sandbox-demo-hmac-secret"  # noqa: S105 - public, clearly-labelled sandbox value
SANDBOX_SECRET_HINT = "sandbox-demo-hmac-secret (synthetic)"  # noqa: S105


def _env(name: str, default: str = "") -> str:
    """Read an env var; unset, empty and whitespace-only are all treated as "use the default".

    Docker Compose `${VAR:-}` forwarding produces empty strings, which must never switch modes.
    """
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip()


def _bool_env(name: str, default: bool = False) -> bool:
    raw = _env(name)
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


def normalize_database_url(url: str) -> str:
    """Accept postgres:// / postgresql:// URLs and pin the psycopg3 driver."""
    url = url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str | None
    webhook_hmac_secret: str
    allow_demo_signer: bool
    faktura_url: str
    ordre_url: str
    faktura_public_url: str
    ordre_public_url: str
    hub_public_url: str
    llm_provider: str
    embedding_provider: str
    embedding_model: str
    fastembed_cache_path: str
    gemini_api_key: str | None
    gemini_model: str
    openai_api_key: str | None
    openai_base_url: str
    openai_model: str
    otel_endpoint: str | None
    max_rows_per_table: int
    max_body_bytes: int
    rate_limit_per_minute: int
    run_migrations_on_startup: bool
    log_level: str

    @property
    def using_sandbox_secret(self) -> bool:
        return self.webhook_hmac_secret == SANDBOX_HMAC_SECRET

    @property
    def demo_signer_enabled(self) -> bool:
        """The public signer is only safe with the public sandbox secret (else it is a signing oracle)."""
        return self.using_sandbox_secret or self.allow_demo_signer


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_db = _env("DATABASE_URL")
    return Settings(
        database_url=normalize_database_url(raw_db) if raw_db else None,
        webhook_hmac_secret=_env("WEBHOOK_HMAC_SECRET") or SANDBOX_HMAC_SECRET,
        allow_demo_signer=_bool_env("ALLOW_DEMO_SIGNER", False),
        faktura_url=_env("FAKTURA_URL", "http://faktura-auditor:8000/health"),
        ordre_url=_env("ORDRE_URL", "http://ordre-parser:8000/health"),
        # Display URLs shown in the public telemetry summary (internal probe URLs are never exposed).
        faktura_public_url=_env("FAKTURA_PUBLIC_URL", "https://faktura.smithaalbaek.dk"),
        ordre_public_url=_env("ORDRE_PUBLIC_URL", "https://ordre.smithaalbaek.dk"),
        hub_public_url=_env("HUB_PUBLIC_URL", "https://hub.smithaalbaek.dk"),
        llm_provider=_env("LLM_PROVIDER", "deterministic").lower(),
        embedding_provider=_env("EMBEDDING_PROVIDER", "onnx").lower(),
        embedding_model=_env("EMBEDDING_MODEL", "sentence-transformers/distiluse-base-multilingual-cased-v2"),
        fastembed_cache_path=_env("FASTEMBED_CACHE_PATH") or os.path.join(tempfile.gettempdir(), "fastembed_cache"),
        gemini_api_key=_env("GEMINI_API_KEY") or None,
        gemini_model=_env("GEMINI_MODEL", "gemini-2.0-flash"),
        openai_api_key=_env("OPENAI_API_KEY") or None,
        openai_base_url=_env("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        openai_model=_env("OPENAI_MODEL", "gpt-4o-mini"),
        otel_endpoint=_env("OTEL_EXPORTER_OTLP_ENDPOINT") or None,
        max_rows_per_table=max(10, _int_env("MAX_ROWS_PER_TABLE", 100)),
        max_body_bytes=max(1024, _int_env("MAX_BODY_BYTES", 64 * 1024)),
        rate_limit_per_minute=max(0, _int_env("RATE_LIMIT_PER_MINUTE", 120)),
        run_migrations_on_startup=_bool_env("RUN_MIGRATIONS_ON_STARTUP", True),
        log_level=_env("LOG_LEVEL", "INFO").upper(),
    )
