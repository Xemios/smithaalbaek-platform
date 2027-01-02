"""Shared fixtures.

- Pure unit / API tests run everywhere (no PostgreSQL needed: the app degrades to its in-memory retriever).
- Integration tests (marker `integration`) need a real PostgreSQL 16 + pgvector:
      docker run -d --name opshub-pg -e POSTGRES_PASSWORD=test -p 55432:5432 pgvector/pgvector:pg16
      TEST_DATABASE_URL=postgresql+psycopg://postgres:test@127.0.0.1:55432/postgres pytest -v
  They are skipped automatically when TEST_DATABASE_URL / DATABASE_URL is unset or unreachable.
  WARNING: integration tests drop and recreate the ops-hub schema in that database.
"""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app import db
from app.config import get_settings, normalize_database_url

DEAD_SIBLING_URL = "http://127.0.0.1:9/health"  # discard port: guaranteed unreachable, fast fail
_PG_URL = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")


def _reset_app_caches() -> None:
    from app import main, rag, ratelimit, summary

    get_settings.cache_clear()
    db.reset_state()
    ratelimit.rate_limiter.reset()
    rag._memory_index_for.cache_clear()
    main._evals_cache.update(at=0.0, report=None, backend=None)
    summary._probe_cache.update(at=0.0, results=None)


def _pg_reachable(url: str) -> tuple[bool, str]:
    try:
        engine = create_engine(normalize_database_url(url), connect_args={"connect_timeout": 3})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True, ""
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


@pytest.fixture(scope="session")
def pg_url() -> str:
    if not _PG_URL:
        pytest.skip("TEST_DATABASE_URL/DATABASE_URL not set — skipping PostgreSQL integration tests")
    ok, err = _pg_reachable(_PG_URL)
    if not ok:
        pytest.skip(f"PostgreSQL not reachable: {err}")
    return normalize_database_url(_PG_URL)


@pytest.fixture()
def nodb_client(monkeypatch):
    """App with no DATABASE_URL at all (degraded mode)."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FAKTURA_URL", DEAD_SIBLING_URL)
    monkeypatch.setenv("ORDRE_URL", DEAD_SIBLING_URL)
    monkeypatch.delenv("WEBHOOK_HMAC_SECRET", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("RATE_LIMIT_PER_MINUTE", raising=False)
    _reset_app_caches()
    from app.main import app

    with TestClient(app) as client:
        yield client
    _reset_app_caches()


@pytest.fixture(scope="session")
def fresh_schema(pg_url):
    """Drop everything and run `alembic upgrade head` from scratch once per session."""
    os.environ["DATABASE_URL"] = pg_url
    _reset_app_caches()
    from alembic import command

    cfg = db.alembic_config()
    engine = create_engine(pg_url)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS knowledge_chunks, webhook_deliveries, automation_runs, alembic_version CASCADE"))
    engine.dispose()
    command.upgrade(cfg, "head")
    yield pg_url


@pytest.fixture()
def pg_client(fresh_schema, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", fresh_schema)
    monkeypatch.setenv("FAKTURA_URL", DEAD_SIBLING_URL)
    monkeypatch.setenv("ORDRE_URL", DEAD_SIBLING_URL)
    monkeypatch.delenv("WEBHOOK_HMAC_SECRET", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("RATE_LIMIT_PER_MINUTE", raising=False)
    _reset_app_caches()
    from app.main import app

    with TestClient(app) as client:
        assert db.state.ready, db.state.last_error
        yield client
    _reset_app_caches()


@pytest.fixture()
def pg_engine(fresh_schema):
    engine = create_engine(fresh_schema)
    yield engine
    engine.dispose()
