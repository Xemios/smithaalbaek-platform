# smithaalbaek.dk — AI/RAG, Idempotent Webhooks, E-Invoicing & ERP Automation Platform

[![CI — Tests, SAST, IaC & Browser E2E](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml)

Production-hosted portfolio, **three live Danish B2B automation & AI microservices**, enterprise workflow blueprints (**n8n**, **Microsoft Power Automate**, **Make.com**), and schema-validated Cloud IaC (**Azure Terraform**, **Kubernetes / Helm**, **Prometheus / OpenTelemetry / Grafana**) built and operated by **Calvin Smith Aalbaek** (Aarhus, Denmark — **Trilingual native: Danish, English & French**).

> **100% synthetic data & hardened runtime:** All four live app containers run on synthetic Danish B2B test data inside non-root, `read_only: true`, capability-dropped (`cap_drop: [ALL]`) Docker containers (with PostgreSQL 16 on an internal-only Docker network) behind Caddy HTTP/3 + HSTS + strict CSP. Architectural trade-offs are documented in **[`docs/ADR-001-architecture-tradeoffs.md`](./docs/ADR-001-architecture-tradeoffs.md)**.

---

## Live Endpoints, Blueprints & One-Page Profiles

| Service / Asset | Live URL / Path | Key Engineering Highlights |
| --- | --- | --- |
| **Portfolio (Danish / English)** | [smithaalbaek.dk](https://smithaalbaek.dk) · [/en/](https://smithaalbaek.dk/en/) · [LinkedIn](https://www.linkedin.com/in/smithaalbaek/) · [Book 15-min intro](https://cal.com/smithaalbaek) | Zero-cookie career & engineering portfolio (WCAG 2.1 AA, strict `script-src 'none'; style-src 'self'` CSP, HTTP/3 + HSTS, RFC 9116 [`security.txt`](https://smithaalbaek.dk/.well-known/security.txt)) |
| **1-Page Profile PDFs (4 Tracks)** | [Engineering EN](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Engineering-EN.pdf) · [Automation & ERP DA](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Automation-ERP-DA.pdf) · [General EN](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf) · [General DA](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf) | Deterministic 1-page A4 profiles generated via WeasyPrint (`pdf/generate_pdf.py`, strict 1-page CI assertion) |
| **Operations, Hybrid RAG & Webhook Hub** | [hub.smithaalbaek.dk](https://hub.smithaalbaek.dk) · [EN](https://hub.smithaalbaek.dk/?lang=en) · [OpenAPI](https://hub.smithaalbaek.dk/api/docs) | Strict **TypeScript + React 19** SPA + **FastAPI** + **PostgreSQL 16 (`pgvector` + Alembic)**: Hybrid RRF RAG (`k=60`) & 28-case eval harness (`100%` P@3, `1.000` MRR), HMAC-SHA256 webhooks + DB `UNIQUE` idempotency + DLQ replay, per-IP `429` rate limiting, Prometheus/OTel telemetry & workflow blueprints |
| **OIOUBL / Peppol XML Invoice Auditor** | [faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk) · [EN](https://faktura.smithaalbaek.dk/?lang=en) · [OpenAPI](https://faktura.smithaalbaek.dk/api/docs) | OIOUBL 2.02 & Peppol BIS 3.0 `<Invoice>` + `<CreditNote>` + line-level `<cac:AllowanceCharge>` audit (`Decimal` + XXE-safe `defusedxml` + read-only SQLite SQL) → e-conomic draft JSON, n8n payload & dispute email |
| **B2B Order-Email → ERP Draft & QA** | [ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk) · [EN](https://ordre.smithaalbaek.dk/?lang=en) · [OpenAPI](https://ordre.smithaalbaek.dk/api/docs) | Messy DA/EN/FR B2B order emails (incl. EAN-13 & export pack multipliers) → structured SKU/qty/date ERP drafts (`e-conomic` / `Business Central` / `Uniconta`) + explicit human-in-the-loop QA flags |
| **Architecture Decision Record** | [`docs/ADR-001-architecture-tradeoffs.md`](./docs/ADR-001-architecture-tradeoffs.md) | Trade-offs behind `:memory:` read-only SQLite vs. Postgres 16 MVCC, Hybrid RRF (`k=60`) + Danish stemming, `Decimal` vs. `extractive-grounded` RAG, same-origin Caddy CSP, and `cap_drop: [ALL]` |
| **Enterprise Workflow Blueprints** | [`n8n`](./workflows/b2b-order-and-invoice-router.json) · [`Power Automate`](./workflows/power-automate/b2b-invoice-and-order-router.json) · [`Make.com`](./workflows/make/b2b-invoice-and-order-blueprint.json) | Importable human-in-the-loop orchestration flows calling all three live services with HMAC webhook signing & Teams/manual approval holds |
| **Cloud IaC, K8s/Helm & Observability** | [`infra/terraform/`](./infra/terraform/) · [`infra/helm/`](./infra/helm/smithaalbaek-platform/) · [`infra/observability/`](./infra/observability/) | Modular **Microsoft Azure Terraform**, **Kubernetes 1.30 / Helm** (`kubeconform`-validated), and **Prometheus + Alertmanager PromQL + OpenTelemetry + Grafana** |

---

## Live-Executed Human-in-the-Loop Orchestration

Import [`workflows/b2b-order-and-invoice-router.json`](./workflows/b2b-order-and-invoice-router.json) into n8n (or inspect the [Microsoft Power Automate](./workflows/power-automate/b2b-invoice-and-order-router.json) and [Make.com](./workflows/make/b2b-invoice-and-order-blueprint.json) blueprints directly on [`hub.smithaalbaek.dk`](https://hub.smithaalbaek.dk)) — clean drafts route automatically while anomalies halt for human approval:

![Executed 2-track n8n workflow calling ordre.smithaalbaek.dk and faktura.smithaalbaek.dk](./workflows/n8n-workflow-screenshot.png)

---

## Architecture, Data, Security & Cloud Hygiene

See **[`docs/ADR-001-architecture-tradeoffs.md`](./docs/ADR-001-architecture-tradeoffs.md)** for the complete architectural rationale and rejected alternatives.

```mermaid
flowchart LR
    U["Browser / Webhook Sender"] -->|"HTTPS HTTP/3 + HSTS + Strict CSP"| C["Caddy Reverse Proxy"]
    C -->|"smithaalbaek.dk"| W["Static Portfolio & 1-Page PDFs (DA / EN)"]
    C -->|"hub.smithaalbaek.dk /*"| UI["ops-hub-ui (React 19 + Strict TS, nginx-unprivileged)"]
    C -->|"hub.smithaalbaek.dk /api/*"| API["ops-hub-api (FastAPI, OTel, Prometheus)"]
    C -->|"faktura.smithaalbaek.dk"| F["faktura-auditor (FastAPI, Decimal, SQLite RO)"]
    C -->|"ordre.smithaalbaek.dk"| O["ordre-parser (FastAPI, QA Engine, SQLite RO)"]
    API -->|"SQLAlchemy 2.0 + psycopg3 + Alembic"| PG[("PostgreSQL 16 + pgvector + tsvector GIN")]
    F & O -->|"Clean vs. Approval Hold"| WF["Power Automate / Make / n8n"]
    WF -->|"HMAC-SHA256 + X-Idempotency-Key"| API
    H["Ubuntu 24.04 VPS (UFW, Fail2ban, Tailscale)"] -.->|"Nightly Encrypted Restic + pg_dump"| B["Off-Site Encrypted Backup"]
```

- **PostgreSQL 16 + `pgvector` + Alembic & Read-Only SQLite:** `ops-hub-api` runs SQLAlchemy 2.0 + `psycopg3` + Alembic migrations (`0001_initial`) against an internal-only `pgvector/pgvector:pg16` database with `tsvector` GIN lexical indexes, `pgvector` cosine similarity, `UNIQUE(idempotency_key)` concurrency safety, and automatic row-cap pruning. Stateless `faktura-auditor` and `ordre-parser` load normalized SQL schemas into `:memory:` SQLite locked via `PRAGMA query_only = ON`.
- **Hybrid RAG, Danish Stemming, Prompt-Injection Guard & Automated Eval Harness:** Combines PostgreSQL `tsvector` (`simple` GIN prefix + Snowball `danish` stemming and compound/inflection normalization) with `pgvector` dense similarity via **Reciprocal Rank Fusion (`RRF`, `k=60`)**, extractive citation grounding (`extractive-grounded`), deterministic prompt-injection blocking, and a checked-in 28-case benchmark (`GET /api/rag/evals`: **`100%` Precision@3, `1.000` MRR, `100%` grounding, `100%` injection block**).
- **HMAC-SHA256 Webhooks, Idempotency, Rate Limiting & Dead-Letter Queue (DLQ):** Constant-time `hmac.compare_digest` verification over raw request bytes (`401` on tamper), race-tested PostgreSQL `UNIQUE` deduplication (`200 deduplicated`), persistent `JSONB` DLQ capture (`202 dlq`) with 1-click idempotent replay (`409` double-replay guard), and sliding-window per-IP `429` rate limiting.
- **Strict TypeScript + React 19 + WCAG 2.1 AA SPA:** Built with Vite 6 & Tailwind CSS (`strict: true`, `noUncheckedIndexedAccess: true`, zero `any`), served from `nginxinc/nginx-unprivileged:1.27-alpine` with zero inline scripts/styles (`script-src 'self'; style-src 'self'`), full keyboard ARIA tabs, `?lang=en|da` + DA/EN toggle, and `0px` horizontal overflow from `320px` mobile to `1280px` desktop.
- **Cloud IaC, Kubernetes Hardening & Observability-as-Code:**
  - **Azure Terraform (`infra/terraform/`):** Azure Container Apps, Azure Database for PostgreSQL 16 Flexible Server (`public_network_access_enabled = false`, delegated VNet subnet + Private DNS Zone, enforced TLS), Key Vault RBAC + User-Assigned Managed Identity, and Log Analytics.
  - **Helm & Kubernetes (`infra/helm/smithaalbaek-platform/`, `infra/k8s/`):** Pod Security Standards `restricted`, `runAsNonRoot`, `readOnlyRootFilesystem`, `cap_drop: [ALL]`, default-deny `NetworkPolicy` (Postgres `5432` reachable only from `ops-hub-api`), HPA, PDB, and `ServiceMonitor` — schema-validated against Kubernetes 1.30 via `kubeconform`.
  - **SRE Stack (`infra/observability/`):** Internal-only Prometheus `/metrics` (`403` externally at Caddy), 6 `promtool`-validated SLO alert rules, OpenTelemetry Collector pipeline, `X-Request-ID` structured JSON logs, pre-provisioned Grafana dashboard overlay, and verified nightly encrypted Restic + `pg_dump` backups.
- **6-Job DevSecOps CI Pipeline ([`.github/workflows/ci.yml`](./.github/workflows/ci.yml)):** Runs **135 automated unit/SQL/Postgres/UI tests** (`72` `ops-hub-api` + `23` `faktura-auditor` + `17` `ordre-parser` + `23` `ops-hub-ui` Vitest) + **`4/4` headless Chromium Playwright E2E suites** + `ruff` & `bandit` SAST + `tsc --noEmit` + `terraform validate`, `helm lint`, `kubeconform`, and `promtool` checks on every push.

---

## Local Development, Testing & IaC Validation

```bash
# 1. Backend unit & PostgreSQL/SQLite test suites
cd apps/faktura-auditor && pytest -v
cd ../ordre-parser && pytest -v
cd ../ops-hub-api && ruff check . && bandit -r app -ll && pytest -v

# 2. Frontend strict TypeScript, Vitest & production build (via Node 22 container or local Node)
docker run --rm -v "$PWD/apps/ops-hub-ui:/app" -w /app node:22-alpine sh -c "npm ci && npx tsc --noEmit && npm test && npm run build"

# 3. Playwright headless Chromium E2E across all 4 web targets (local or E2E_LIVE=1)
pytest -v e2e/test_browser_e2e.py

# 4. Build & launch all 5 hardened services (+ optional Prometheus/Grafana overlay)
cp -n .env.example .env
docker compose up -d --build
# Optional local Prometheus + Grafana overlay:
# docker compose -f docker-compose.yml -f infra/observability/docker-compose.observability.yml up -d

# 5. Validate Azure Terraform, Helm/Kubernetes 1.30 schemas & Prometheus rules
docker run --rm -v "$PWD/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 init -backend=false && \
  docker run --rm -v "$PWD/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 validate
docker run --rm -v "$PWD/infra/helm/smithaalbaek-platform:/chart" alpine/helm:3.16 lint /chart
```

---

## Dansk oversigt

Produktionskørende ingeniør- og automatiseringsportefølje, tre interaktive applikationer og fuld Cloud/DevSecOps-infrastruktur bygget og driftet af **Calvin Smith Aalbaek** (Aarhus · **Dansk, engelsk & fransk som modersmål** — tilgængelig for fuldtid hybrid i Aarhus / remote eller teknisk projektansættelse):

- **[hub.smithaalbaek.dk](https://hub.smithaalbaek.dk) ([OpenAPI](https://hub.smithaalbaek.dk/api/docs)):** Tosproget (DA/EN) Operations, Hybrid RAG & Webhook Hub i strict TypeScript/React 19, FastAPI og PostgreSQL 16 (`pgvector` + Alembic) med dansk/engelsk Reciprocal Rank Fusion RAG + 28-case eval-scorecard (`100 %` Precision@3 · `1,000` MRR), HMAC-SHA256 webhooks med `UNIQUE`-idempotens og Dead-Letter Queue replay samt JSON-blueprints til **Power Automate**, **Make.com** og **n8n**.
- **[faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk) ([EN](https://faktura.smithaalbaek.dk/?lang=en) · [OpenAPI](https://faktura.smithaalbaek.dk/api/docs)):** Tosproget (DA/EN) kontrol af danske OIOUBL 2.02 / Peppol BIS 3.0 XML-fakturaer, `<CreditNote>` og linjerabatter (`<cac:AllowanceCharge>`) linje for linje mod rabataftaler og 25 % moms (`Decimal` + `defusedxml`) → e-conomic leverandørkladde, n8n-payload og reklamationsmail.
- **[ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk) ([EN](https://ordre.smithaalbaek.dk/?lang=en) · [OpenAPI](https://ordre.smithaalbaek.dk/api/docs)):** Tosproget (DA/EN) parser der konverterer ustrukturerede DA/EN/FR B2B-ordremails (inkl. EAN-13 og eksport-pakkemultiplikatorer) til ERP-ordrekladder (`e-conomic`, `Business Central`, `Uniconta`) med deterministiske QA-flag.
- **Arkitektur ([`ADR-001`](./docs/ADR-001-architecture-tradeoffs.md)), Cloud IaC & QA:** Modulær **Azure Terraform**, **Kubernetes/Helm**, **Prometheus/OpenTelemetry/Grafana**, hærdet Ubuntu 24.04 VPS med Caddy HTTPS og krypterede Restic-backups samt 6-jobs GitHub Actions CI (`135` unit/DB/UI-tests + `4/4` Playwright E2E + `ruff` + `bandit`).
