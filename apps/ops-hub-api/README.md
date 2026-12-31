# ops-hub-api

Backend for **hub.smithaalbaek.dk**: Calvin Smith Aalbaek's operations, hybrid RAG and webhook hub.
It runs on Python 3.12, FastAPI, PostgreSQL 16 with pgvector, SQLAlchemy 2.0, psycopg 3 and Alembic.
All data is synthetic.

| Capability | Implementation |
| --- | --- |
| Schema & migrations | Alembic (`alembic/versions/0001_initial.py`). Runs at startup under `pg_advisory_xact_lock`. |
| Hybrid RAG | Two rankers. Lexical: tsvector (`simple` config) with a GIN index and `ts_rank_cd`. Vector: pgvector `vector(64)` cosine `<=>` on an HNSW index. The two ranked lists are fused with **RRF (k = 60)**. |
| Embeddings | Deterministic 64-dim vectors built in pure Python: a bilingual DA/EN domain-concept block plus hashed character trigrams (`app/embeddings.py`). |
| Answering | `DeterministicGroundedProvider` (extractive, every sentence cited) is the default. `GeminiLLMProvider` and `OpenAICompatibleProvider` are optional, and their answers are rejected unless every citation names a chunk that was actually retrieved. |
| Guardrails | Prompt-injection, secret-exfiltration and SQL/tool-abuse patterns (DA + EN) are refused before retrieval runs. Off-topic questions get "no context" instead of a guess. |
| Evals | `evals/benchmark.py`: 19 DA/EN retrieval cases and 3 injection cases, scored on Precision@3, MRR, citation grounding and injection block rate. Served at `GET /api/rag/evals`. |
| Webhooks | HMAC-SHA256 over the raw bytes, checked with `hmac.compare_digest`. `UNIQUE(idempotency_key)`, with `IntegrityError` race handling. Failed deliveries go to a DLQ (status `dlq`) and can be replayed (409 on a second replay). |
| Observability | Prometheus metrics `opshub_*`. OpenTelemetry spans go to OTLP/HTTP when configured, otherwise to a bounded in-memory buffer. JSON logs carry `request_id` and `trace_id`. |
| Blueprints | Importable JSON for Power Automate (Logic Apps), Make.com and n8n (`app/blueprints.py`). |

## Environment variables

| Variable | Default | Notes |
| --- | --- | --- |
| `DATABASE_URL` | *(unset → degraded in-memory mode)* | Example: `postgresql+psycopg://opshub:***@ops-hub-db:5432/opshub`. `postgres://` and `postgresql://` URLs are also accepted. |
| `WEBHOOK_HMAC_SECRET` | `sandbox-demo-hmac-secret` | The default is a public sandbox value. **Set a real secret** before accepting real events. Once a private secret is set, `POST /api/webhooks/sign-demo` returns **403**, so it cannot be used as a signing oracle. Empty values count as unset. |
| `ALLOW_DEMO_SIGNER` | `false` | Explicitly re-enables the public signer while a private secret is configured. Use only for local testing. |
| `FAKTURA_URL` / `ORDRE_URL` | `http://faktura-auditor:8000/health` / `http://ordre-parser:8000/health` | Sibling health probes. They use a 2 s timeout and are cached for 10 s. |
| `FAKTURA_PUBLIC_URL` / `ORDRE_PUBLIC_URL` / `HUB_PUBLIC_URL` | `https://faktura.smithaalbaek.dk` / `https://ordre.smithaalbaek.dk` / `https://hub.smithaalbaek.dk` | These are the URLs shown in `services[*].url` in the telemetry summary. Internal probe URLs are never exposed. |
| `LLM_PROVIDER` | `deterministic` | Set to `gemini` (needs `GEMINI_API_KEY`, `GEMINI_MODEL`) or `openai` (needs `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`). |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | *(unset)* | Example: `http://otel-collector:4318`. When unset, spans stay in memory. |
| `MAX_ROWS_PER_TABLE` | `100` | Maximum rows kept in `webhook_deliveries` and `automation_runs`. |
| `MAX_BODY_BYTES` | `65536` | Request-size cap. Larger requests get 413, including chunked bodies sent without `Content-Length`. |
| `RUN_MIGRATIONS_ON_STARTUP` | `true` | |
| `LOG_LEVEL` | `INFO` | |

## Local development & tests

```bash
docker run -d --name opshub-pg -e POSTGRES_USER=opshub -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=opshub \
  -p 127.0.0.1:55432:5432 pgvector/pgvector:pg16
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://opshub:dev@127.0.0.1:55432/opshub
.venv/bin/alembic upgrade head
TEST_DATABASE_URL=$DATABASE_URL .venv/bin/pytest -v      # unit + API + PostgreSQL integration tests
.venv/bin/ruff check . && .venv/bin/bandit -r app -ll    # lint + SAST (pinned: ruff 0.17.8, bandit 1.8.3)
.venv/bin/python -m evals.benchmark                      # prints the RAG scorecard
.venv/bin/uvicorn app.main:app --reload                  # http://127.0.0.1:8000/api/docs
```

If `TEST_DATABASE_URL`/`DATABASE_URL` is unset or unreachable, the integration tests are **skipped** and the
unit/API tests still run. Integration tests drop and recreate the ops-hub tables, so use a throwaway database.

## Container

```bash
docker build -t smithaalbaek-ops-hub-api .                      # runtime image (non-root `app`, uvicorn :8000)
docker build --target test -t smithaalbaek-ops-hub-api:test .   # test image (pytest)
```

The container is built for `read_only: true` with a `/tmp` tmpfs. Bytecode is precompiled at build time, and nothing is
written to the app directory at runtime. Keep `/metrics` internal: don't route it through Caddy.

Full Docker verification (throwaway pgvector container on a temp network, alembic, pytest, read-only smoke test):
`docker build -t smithaalbaek-ops-hub-api:latest . && docker build --target test -t smithaalbaek-ops-hub-api:test . && scripts/verify-docker.sh`
