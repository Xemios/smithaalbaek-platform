"""Database engine/session management, Alembic-on-startup and degraded-mode tracking.

Design notes:
- psycopg3 driver via `postgresql+psycopg://` URLs, `pool_pre_ping` so a restarted Postgres
  container never leaves the API holding dead connections.
- Migrations run in-process via the Alembic command API under a Postgres advisory lock, so
  several replicas/workers can boot at once without racing `CREATE TABLE`.
- Nothing is ever written to the (read-only) application directory at runtime.
- If Postgres is unreachable the API still boots in *degraded* mode (health reports it,
  RAG falls back to the in-memory retriever) and re-attempts initialisation lazily.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings

logger = logging.getLogger("ops_hub.db")

BASE_DIR = Path(__file__).resolve().parent.parent
ALEMBIC_INI = BASE_DIR / "alembic.ini"
ALEMBIC_DIR = BASE_DIR / "alembic"
MIGRATION_LOCK_ID = 7_316_402_113  # arbitrary, stable advisory-lock key for ops-hub-api migrations
RETRY_INTERVAL_SECONDS = 15.0


class DatabaseState:
    def __init__(self) -> None:
        self.engine: Engine | None = None
        self.session_factory: sessionmaker[Session] | None = None
        self.ready = False
        self.pgvector = False
        self.last_error: str | None = None
        self.last_attempt = 0.0
        self.lock = threading.Lock()


state = DatabaseState()


def get_engine() -> Engine | None:
    settings = get_settings()
    if not settings.database_url:
        return None
    if state.engine is None:
        state.engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_recycle=1800,
            connect_args={"connect_timeout": 3, "application_name": "ops-hub-api"},
        )
        state.session_factory = sessionmaker(bind=state.engine, expire_on_commit=False)
    return state.engine


def alembic_config(connection=None):
    from alembic.config import Config

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(ALEMBIC_DIR))
    cfg.attributes["configure_logger"] = False
    if connection is not None:
        cfg.attributes["connection"] = connection
    return cfg


def run_migrations(engine: Engine) -> None:
    """`alembic upgrade head` under a transaction-scoped advisory lock."""
    from alembic import command

    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": MIGRATION_LOCK_ID})
        command.upgrade(alembic_config(conn), "head")


def initialize(force: bool = False) -> bool:
    """Run migrations + idempotent seed. Safe to call repeatedly; rate-limited when failing."""
    settings = get_settings()
    engine = get_engine()
    if engine is None:
        state.last_error = "DATABASE_URL not configured"
        return False
    if state.ready and not force:
        return True
    now = time.monotonic()
    if not force and state.last_attempt and now - state.last_attempt < RETRY_INTERVAL_SECONDS:
        return False
    if not state.lock.acquire(blocking=False):
        return state.ready
    try:
        state.last_attempt = now
        if settings.run_migrations_on_startup:
            run_migrations(engine)
        from .seed import seed_all

        with session_scope() as session:
            seed_all(session)
        state.pgvector = check_pgvector(engine)
        state.ready = True
        state.last_error = None
        logger.info("database initialised", extra={"pgvector": state.pgvector})
        return True
    except Exception as exc:
        state.ready = False
        state.last_error = f"{type(exc).__name__}: {exc}"[:300]
        logger.warning("database initialisation failed; running degraded", extra={"error": state.last_error})
        return False
    finally:
        state.lock.release()


def check_pgvector(engine: Engine) -> bool:
    with engine.connect() as conn:
        return bool(conn.execute(text("SELECT count(*) FROM pg_extension WHERE extname = 'vector'")).scalar())


def ping() -> tuple[bool, float]:
    engine = get_engine()
    if engine is None:
        return False, 0.0
    start = time.perf_counter()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, (time.perf_counter() - start) * 1000
    except Exception as exc:
        state.last_error = f"{type(exc).__name__}: {exc}"[:300]
        return False, (time.perf_counter() - start) * 1000


def db_available() -> bool:
    """True when the schema is migrated/seeded and the DB answers; lazily retries init."""
    if get_engine() is None:
        return False
    if not state.ready:
        initialize()
    return state.ready


@contextmanager
def session_scope() -> Iterator[Session]:
    if state.session_factory is None:
        get_engine()
    if state.session_factory is None:
        raise RuntimeError("DATABASE_URL not configured")
    session = state.session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_state() -> None:
    """Test helper: dispose the engine so a new DATABASE_URL is picked up."""
    if state.engine is not None:
        state.engine.dispose()
    state.engine = None
    state.session_factory = None
    state.ready = False
    state.pgvector = False
    state.last_error = None
    state.last_attempt = 0.0
