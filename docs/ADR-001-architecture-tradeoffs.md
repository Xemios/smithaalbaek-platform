# ADR-001: Architectural Trade-Offs Across Storage, Hybrid RAG, Deterministic Finance & Edge Hardening

- **Status:** Accepted
- **Date:** 2026-12-31
- **Author:** Calvin Smith Aalbaek
- **Scope:** `smithaalbaek-platform` (`ops-hub-api`, `ops-hub-ui`, `faktura-auditor`, `ordre-parser`, Caddy edge proxy, Docker Compose & Kubernetes/Azure manifests)

---

## Context

`smithaalbaek-platform` runs three public interactive microservices (`hub.smithaalbaek.dk`, `faktura.smithaalbaek.dk`, `ordre.smithaalbaek.dk`) plus a static bilingual portfolio (`smithaalbaek.dk`) on a single hardened Ubuntu 24.04 host, with deployment parity targeting Azure Container Apps (`infra/terraform/`) and Kubernetes 1.30 (`infra/helm/`).

Because all endpoints are publicly reachable without login gates so engineering leads and operations teams can test real payloads immediately, every architectural choice had to balance four constraints:
1. **Zero financial or schema hallucination** when auditing Danish OIOUBL 2.02 / Peppol BIS 3.0 XML invoices and B2B order emails.
2. **True concurrency safety and persistent state** for HMAC-authenticated webhook deduplication, Dead-Letter Queue (DLQ) replay, and bilingual Hybrid RAG retrieval.
3. **Strict containment** against XXE, prompt injection, cross-site scripting (XSS), container privilege escalation, and noisy-neighbor floods.
4. **Operational simplicity and deterministic CI verification** (fast local/CI reproduction without paid third-party API dependencies).

---

## Decisions & Trade-Offs

### 1. Per-Thread Read-Only `:memory:` SQLite vs. PostgreSQL 16 MVCC

We intentionally use **two different relational engines** matched to workload mutability rather than forcing every service onto one shared database:

| Dimension | `faktura-auditor` & `ordre-parser` (`SQLite :memory:`) | `ops-hub-api` (`PostgreSQL 16 + pgvector`) |
| --- | --- | --- |
| **Workload profile** | Stateless single-request validation against version-controlled reference catalogs (wholesale discount agreements & B2B SKU catalogs) | Stateful concurrent writes (`webhook_deliveries`, `automation_runs`) and indexed hybrid retrieval (`knowledge_chunks`) |
| **Concurrency & isolation** | Per-thread in-memory connection seeded from `sql/schema.sql` + `sql/seed.sql` and locked via `PRAGMA query_only = ON` | Full MVCC via SQLAlchemy 2.0 + `psycopg3` connection pooling and Alembic migrations (`0001_initial`) |
| **Why chosen** | Zero network hop (<0.2 ms parameterized `JOIN` lookups), impossible for public users to mutate reference catalogs, works seamlessly inside `read_only: true` containers | Enforces atomic `UNIQUE(idempotency_key)` deduplication under concurrent webhook retries, supports `JSONB` DLQ payloads, `TSVECTOR` GIN indexes, and `pgvector` cosine distance |
| **Trade-off accepted** | Reference catalogs update via Git/container deploy rather than live runtime CRUD | Requires dedicated internal network isolation, connection pooling, row-cap pruning (`MAX_ROWS_PER_TABLE`), and nightly `pg_dump` + Restic verification |

**Rejected alternative:** Sharing a single writable SQLite file across `ops-hub-api` workers over a Docker volume. Under concurrent webhook bursts, SQLite's database-level write lock introduces `SQLITE_BUSY` contention and cannot provide `pgvector` + `tsvector` hybrid indexing.

---

### 2. Hybrid `tsvector` + `pgvector` Reciprocal Rank Fusion (`RRF`, `k=60`) & Danish Normalization

Pure dense vector search and pure lexical search each fail on common Danish B2B and ERP queries:
- **Why pure vector search fails:** Operational users query exact identifiers (`konto 1390`, `VVS-309210`, `OIOUBL 2.02`, `X-Hub-Signature-256`, `409 Conflict`). Dense embeddings smear exact alphanumeric codes across nearby concepts.
- **Why naive `to_tsvector('simple', ...)` fails in Danish:** Danish compounds and inflected nouns (`momssats` vs. `moms`, `fakturaer`/`fakturaen` vs. `faktura`, `rabataftaler` vs. `rabataftale`, `ordremails` vs. `ordremail`) do not match exact whitespace tokens under `'simple'` alone.

**Decision:**
- Combine **lexical full-text search** (PostgreSQL `TSVECTOR` GIN index weighted `A` on `section`/`keywords` and `B` on `content`, augmented with Danish compound/inflection normalization and prefix/stem matching) with **dense vector similarity** (`pgvector` cosine distance).
- Fuse both ranked lists using **Reciprocal Rank Fusion (`RRF`)** with smoothing constant `k = 60`:
  $$\text{RRF}(d) = \sum_{m \in \{\text{lexical}, \text{vector}\}} \frac{1}{60 + \text{rank}_m(d)}$$
- **Why `k = 60` over weighted linear score combination:** PostgreSQL `ts_rank_cd` scores are unbounded and sensitive to document length, whereas cosine similarities lie in $[-1, 1]$. Linear score blending requires fragile min-max calibration whenever chunks change; rank-based RRF (`k = 60`, Cormack et al.) is scale-invariant and rewards consensus across lexical and semantic signals without letting one outlier score dominate.
- **Verification gate:** Every retrieval change is gated in CI against `apps/ops-hub-api/evals/benchmark.py` (`Precision@3`, `MRR`, citation grounding, and 100% prompt-injection block rate), explicitly covering bilingual UI preset queries such as Danish VAT (`Moms (DA)` → `moms-25-procent-beregning`).

---

### 3. Deterministic `Decimal` Finance vs. Extractive-Grounded RAG (`extractive-grounded`)

We draw a hard architectural boundary between **deterministic financial computation** and **text retrieval/synthesis**:

1. **Zero LLM involvement in financial math or XML validation (`faktura-auditor`):**
   - Electronic invoices are parsed exclusively with XXE-hardened `defusedxml` (rejecting `DOCTYPE`, external entities, and payloads >512 KB).
   - Line extensions, wholesale discount percentages, unagreed surcharges, and 25% Danish VAT (`moms`) are computed strictly with Python `decimal.Decimal` (`ROUND_HALF_UP` to `0.01 DKK`) — eliminating both IEEE-754 binary floating-point drift (`0.1 + 0.2 != 0.3`) and probabilistic LLM arithmetic errors.
   - All downstream ERP outputs are strictly **draft-first** (never auto-posting directly to general ledger accounts without human approval on flagged anomalies).
2. **Default `extractive-grounded` RAG synthesis (`ops-hub-api`):**
   - The public sandbox defaults to deterministic extractive synthesis (`provider: "extractive-grounded"`), assembling answers directly from top-ranked verified chunks with explicit `[chunk-id]` citations in ~3 ms.
   - **Trade-off accepted:** Output prose is concise and extractive rather than conversational free-form text, in exchange for **zero hallucinated policies/VAT rates, zero external LLM API latency or quota exhaustion on a public demo, and 100% reproducible CI assertions**. An explicit provider interface (`LLM_PROVIDER`) isolates optional generative LLM synthesis behind post-generation citation verification.

---

### 4. Same-Origin Caddy Edge Routing & Per-Surface Strict CSP

Rather than exposing backend FastAPI ports or configuring permissive cross-origin headers (`Access-Control-Allow-Origin: *`), Caddy (`v2`) terminates TLS (HTTP/2 + HTTP/3 + `HSTS max-age=31536000; includeSubDomains`) and enforces per-surface security boundaries:

- **Same-origin SPA + API composition on `hub.smithaalbaek.dk`:** Caddy routes `/api/*` and `/health` to `ops-hub-api` (`127.0.0.1:8103`) and `/*` to `ops-hub-ui` (`127.0.0.1:8104`) under the exact same origin. This eliminates browser CORS preflight overhead and removes cross-origin credential/token exposure.
- **Zero-script / zero-inline Content Security Policies:**
  - `smithaalbaek.dk` (static portfolio & `/pilot/`): `default-src 'self'; script-src 'none'; style-src 'self'` — zero JavaScript execution surface and zero inline styles.
  - `hub.smithaalbaek.dk` (Vite React 19 SPA): compiled assets only (`script-src 'self'; style-src 'self'`), disallowing `unsafe-inline` and `unsafe-eval`.
- **Edge telemetry & payload guards:** `/metrics*` is blocked with `403 Forbidden` at Caddy so Prometheus scraping stays strictly internal, and `request_body max_size` caps (`256KB` `ordre`, `512KB` `hub`, `1MB` `faktura`) drop oversized payloads before they reach Python workers.

---

### 5. Defense-in-Depth Container Hardening (`cap_drop: [ALL]`)

Every application container in `docker-compose.yml` (and mirrored in `infra/helm/` Pod `securityContext`) runs under least-privilege runtime constraints:

- **Non-root execution & immutable code:** Images run as unprivileged UIDs (`app` / `nginx-unprivileged` UID `101`) with `/app` owned by `root:root` and `read_only: true` root filesystems; ephemeral scratch space is restricted to memory-backed `tmpfs` (`/tmp`, `/var/cache/nginx`).
- **Kernel surface reduction:** `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, `pids_limit: 128` (fork-bomb containment), and explicit CPU/memory limits (`256m–512m`).
- **Network segmentation:** Application ports bind exclusively to host loopback (`127.0.0.1:8101–8104`), preventing Docker `iptables` rules from bypassing `ufw` on `0.0.0.0`. `ops-hub-db` (`pgvector/pgvector:pg16`) publishes **zero** host ports and is reachable solely on the internal bridge network (and restricted solely to `ops-hub-api` via default-deny Kubernetes `NetworkPolicy`).

---

## Consequences

- **Positive:** Any reviewer can inspect live OpenAPI schemas (`/api/docs`), fire tampered HMAC webhooks (`401`), replay DLQ events (`202` → `200` → `409`), run the RAG evaluation suite live, and verify zero browser console/CSP errors via headless Chromium Playwright E2E (`e2e/test_browser_e2e.py`).
- **Maintenance discipline:** Because `style-src 'self'` and `read_only: true` are enforced in production, any accidental inline style attribute or filesystem write outside `/tmp` fails immediately during local Docker verification and Playwright CI before reaching production.
