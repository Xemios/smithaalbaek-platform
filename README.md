# smithaalbaek.dk — AI/RAG, Idempotent Webhooks, E-Invoicing & ERP Automation Platform

[![CI — Tests, SAST, IaC & Browser E2E](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml)

Production-hosted portfolio, **three live Danish B2B automation & AI microservices**, enterprise workflow blueprints (**n8n**, **Microsoft Power Automate**, **Make.com**), and schema-validated Cloud IaC (**Azure Terraform**, **Kubernetes / Helm**, **Prometheus / OpenTelemetry / Grafana**) built and operated by **Calvin Smith Aalbaek** (Aarhus, Denmark).

> **100% synthetic data & hardened runtime:** All four live app containers run on synthetic Danish B2B test data inside non-root, `read_only: true`, capability-dropped (`cap_drop: [ALL]`) Docker containers (with PostgreSQL 16 on an internal-only Docker network) behind Caddy HTTP/3 + HSTS + strict CSP.

---

## Live Endpoints, Blueprints & One-Page Profiles

| Service / Asset | Live URL / Path | Key Engineering Highlights |
| --- | --- | --- |
| **Portfolio (Danish / English)** | [smithaalbaek.dk](https://smithaalbaek.dk) · [/en/](https://smithaalbaek.dk/en/) | Zero-cookie landing page (WCAG 2.1 AA, strict `script-src 'none'` CSP, HTTP/3 + HSTS) |
| **1-Page Profile PDF (EN / DA)** | [English PDF](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf) · [Danish PDF](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf) | Project-first 1-page A4 profile generated deterministically via WeasyPrint |
| **Operations, Hybrid RAG & Webhook Hub** | [hub.smithaalbaek.dk](https://hub.smithaalbaek.dk) | Strict **TypeScript + React 19** SPA + **FastAPI** + **PostgreSQL 16 (`pgvector` + Alembic)**: Hybrid RRF RAG & 22-case eval harness (`100%` P@3, `0.974` MRR), HMAC-SHA256 webhooks + DB `UNIQUE` idempotency + DLQ replay, Prometheus/OTel telemetry & workflow blueprints |
| **OIOUBL / Peppol XML Invoice Auditor** | [faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk) · [OpenAPI](https://faktura.smithaalbaek.dk/api/docs) | OIOUBL 2.02 & Peppol BIS 3.0 XML line-by-line audit (`Decimal` + XXE-safe `defusedxml` + read-only SQLite SQL) → e-conomic draft JSON, n8n payload & Danish dispute email |
| **B2B Order-Email → ERP Draft & QA** | [ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk) · [OpenAPI](https://ordre.smithaalbaek.dk/api/docs) | Messy Danish B2B order emails → structured SKU/qty/date ERP drafts (`e-conomic` / `Business Central` / `Uniconta`) + explicit human-in-the-loop QA flags |
| **Enterprise Workflow Blueprints** | [`n8n`](./workflows/b2b-order-and-invoice-router.json) · [`Power Automate`](./workflows/power-automate/b2b-invoice-and-order-router.json) · [`Make.com`](./workflows/make/b2b-invoice-and-order-blueprint.json) | Importable human-in-the-loop orchestration flows calling all three live services with HMAC webhook signing & Teams/manual approval holds |
| **Cloud IaC, K8s/Helm & Observability** | [`infra/terraform/`](./infra/terraform/) · [`infra/helm/`](./infra/helm/smithaalbaek-platform/) · [`infra/observability/`](./infra/observability/) | Modular **Microsoft Azure Terraform**, **Kubernetes 1.30 / Helm** (`kubeconform`-validated), and **Prometheus + Alertmanager PromQL + OpenTelemetry + Grafana** |

---

## Live-Executed Human-in-the-Loop Orchestration

Import [`workflows/b2b-order-and-invoice-router.json`](./workflows/b2b-order-and-invoice-router.json) into n8n (or inspect the [Microsoft Power Automate](./workflows/power-automate/b2b-invoice-and-order-router.json) and [Make.com](./workflows/make/b2b-invoice-and-order-blueprint.json) blueprints directly on [`hub.smithaalbaek.dk`](https://hub.smithaalbaek.dk)) — clean drafts route automatically while anomalies halt for human approval:

![Executed 2-track n8n workflow calling ordre.smithaalbaek.dk and faktura.smithaalbaek.dk](./workflows/n8n-workflow-screenshot.png)

---

## Architecture, Data, Security & Cloud Hygiene

```mermaid
flowchart LR
    U["Browser / Webhook Sender"] -->|"HTTPS HTTP/3 + HSTS + Strict CSP"| C["Caddy Reverse Proxy"]
    C -->|"smithaalbaek.dk"| W["Static Portfolio & 1-Page PDFs (DA / EN)"]
    C -->|"hub.smithaalbaek.dk /*"| UI["ops-hub-ui (React 19 + Strict TS, nginx-unprivileged)"]
    C -->|"hub.smithaalbaek.dk /api/*"| API["ops-hub-api (FastAPI, OTel, Prometheus)"]
    C -->|"faktura.smithaalbaek.dk"| F["faktura-auditor (FastAPI, Decimal, SQLite RO)"]
    C -->|"ordre.smithaalbaek.dk"| O["ordre-parser (FastAPI, QA Engine, SQLite RO)"]
    API -->|"SQLAlchemy 2.0 + psycopg3 + Alembic"| PG[("PostgreSQL 16 + pgvector HNSW + tsvector GIN")]
    F & O -->|"Clean vs. Approval Hold"| WF["Power Automate / Make / n8n"]
    WF -->|"HMAC-SHA256 + X-Idempotency-Key"| API
    H["Ubuntu 24.04 VPS (UFW, Fail2ban, Tailscale)"] -.->|"Nightly Encrypted Restic"| B["Off-Site Encrypted Backup"]
```

- **PostgreSQL 16 + `pgvector` + Alembic & Read-Only SQLite:** `ops-hub-api` runs SQLAlchemy 2.0 + `psycopg3` + Alembic migrations (`0001_initial`) against an internal-only `pgvector/pgvector:pg16` database with `tsvector` GIN lexical indexes, `pgvector` HNSW cosine indexes, `UNIQUE(idempotency_key)` concurrency safety, and automatic row-cap pruning. Stateless `faktura-auditor` and `ordre-parser` load normalized SQL schemas into `:memory:` SQLite locked via `PRAGMA query_only = ON`.
- **Hybrid RAG, Prompt-Injection Guard & Automated Eval Harness:** Combines PostgreSQL `tsvector` (`simple` dictionary for Danish/English SKU & OIOUBL terms) and `pgvector` dense similarity via **Reciprocal Rank Fusion (`RRF`, `k=60`)**, post-generation citation grounding checks, deterministic prompt-injection blocking, and a checked-in 22-case benchmark (`GET /api/rag/evals`: **`100%` Precision@3, `0.974` MRR, `100%` grounding, `100%` injection block**).
- **HMAC-SHA256 Webhooks, Idempotency & Dead-Letter Queue (DLQ):** Constant-time `hmac.compare_digest` verification over raw request bytes (`401` on tamper), race-tested PostgreSQL `UNIQUE` deduplication (`200 deduplicated`), and persistent `JSONB` DLQ capture (`202 dlq`) with 1-click idempotent replay (`409` double-replay guard).
- **Strict TypeScript + React 19 + WCAG 2.1 AA SPA:** Built with Vite 6 & Tailwind CSS (`strict: true`, `noUncheckedIndexedAccess: true`, zero `any`), served from `nginxinc/nginx-unprivileged:1.27-alpine` with zero inline scripts/styles (`script-src 'self'; style-src 'self'`), full keyboard ARIA tabs, DA/EN toggle, and `0px` horizontal overflow from `320px` mobile to `1280px` desktop.
- **Cloud IaC, Kubernetes Hardening & Observability-as-Code:**
  - **Azure Terraform (`infra/terraform/`):** Azure Container Apps, Azure Database for PostgreSQL 16 Flexible Server (`public_network_access_enabled = false`, delegated VNet subnet + Private DNS Zone, enforced TLS), Key Vault RBAC + User-Assigned Managed Identity, and Log Analytics.
  - **Helm & Kubernetes (`infra/helm/smithaalbaek-platform/`, `infra/k8s/`):** Pod Security Standards `restricted`, `runAsNonRoot`, `readOnlyRootFilesystem`, `cap_drop: [ALL]`, default-deny `NetworkPolicy` (Postgres `5432` reachable only from `ops-hub-api`), HPA, PDB, and `ServiceMonitor` — schema-validated against Kubernetes 1.30 via `kubeconform`.
  - **SRE Stack (`infra/observability/`):** Internal-only Prometheus `/metrics` (`403` externally at Caddy), 6 `promtool`-validated SLO alert rules, OpenTelemetry Collector pipeline, `X-Request-ID` structured JSON logs, and pre-provisioned Grafana dashboard overlay.
- **6-Job DevSecOps CI Pipeline ([`.github/workflows/ci.yml`](./.github/workflows/ci.yml)):** Runs **122 automated unit/SQL/Postgres/UI tests** (`67` `ops-hub-api` + `20` `faktura-auditor` + `15` `ordre-parser` + `20` `ops-hub-ui` Vitest) + **`4/4` headless Chromium Playwright E2E suites** + `ruff` & `bandit` SAST + `tsc --noEmit` + `terraform validate`, `helm lint`, `kubeconform`, and `promtool` checks on every push.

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

Produktionskørende portefølje, tre interaktive applikationer og fuld Cloud/DevSecOps-infrastruktur bygget og driftet af **Calvin Smith Aalbaek** (Aarhus — tilgængelig for fuldtid remote/hybrid, lønnet deltid, projektansættelse eller afgrænset pilot):

- **[hub.smithaalbaek.dk](https://hub.smithaalbaek.dk):** Tosproget (DA/EN) Operations, Hybrid RAG & Webhook Hub i strict TypeScript/React 19, FastAPI og PostgreSQL 16 (`pgvector` + Alembic) med Reciprocal Rank Fusion RAG + live eval-scorecard (`100 %` Precision@3 · `0,974` MRR), HMAC-SHA256 webhooks med `UNIQUE`-idempotens og Dead-Letter Queue replay samt JSON-blueprints til **Power Automate**, **Make.com** og **n8n**.
- **[faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk):** Kontrollerer danske OIOUBL 2.02 / Peppol BIS 3.0 XML-leverandørfakturaer linje for linje mod rabataftaler og 25 % moms (`Decimal` + `defusedxml`) → e-conomic leverandørkladde, n8n-payload og reklamationsmail.
- **[ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk):** Konverterer ustrukturerede danske B2B-ordremails til ERP-ordrekladder (`e-conomic`, `Business Central`, `Uniconta`) med deterministiske QA-flag.
- **Cloud IaC, Observability & QA:** Modulær **Azure Terraform**, **Kubernetes/Helm**, **Prometheus/OpenTelemetry/Grafana**, hærdet Ubuntu 24.04 VPS med Caddy HTTPS og krypterede Restic-backups samt 6-jobs GitHub Actions CI (`pytest`, `Vitest`, Playwright E2E, `ruff`, `bandit`).
