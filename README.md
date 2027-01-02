# smithaalbaek.dk — AI/RAG, Idempotent Webhooks, E-Invoicing & ERP Automation Platform

[![CI — Tests, SAST, IaC & Browser E2E](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

Production-hosted portfolio, **three live European B2B automation & AI microservices**, enterprise workflow blueprints (**n8n**, **Microsoft Power Automate**, **Make.com**), and schema-validated Cloud IaC (**Azure Terraform**, **Kubernetes / Helm**, **Prometheus / OpenTelemetry / Grafana**) built and operated by **Calvin Smith Aalbaek** (Aarhus, Denmark — **Trilingual native: Danish, English & French** · Independent Software & Automation Engineer, **2021–Present**).

- **3-Door Hiring Menu (Paid Only):** **1) Full-Time** (Aarhus Hybrid 1–3d/wk or EU Remote) · **2) Paid Part-Time** (`15–25h/wk`) · **3) Paid 1–2 Week Backlog Trial Sprint** (`15–20h` via Factofly / Worksome / CVR)

> **100% synthetic data & hardened runtime:** All four live app containers run on synthetic Danish/French B2B test data inside non-root, `read_only: true`, capability-dropped (`cap_drop: [ALL]`) Docker containers (with PostgreSQL 16 on an internal-only Docker network) behind Caddy HTTP/3 + HSTS + strict CSP. Architectural trade-offs are documented in **[`docs/ADR-001-architecture-tradeoffs.md`](./docs/ADR-001-architecture-tradeoffs.md)**.

---

## Live Endpoints, Blueprints & One-Page Profiles

| Service / Asset | Live URL / Path | Key Engineering Highlights |
| --- | --- | --- |
| **Portfolio (Danish / English)** | [smithaalbaek.dk](https://smithaalbaek.dk) · [/en/](https://smithaalbaek.dk/en/) · [LinkedIn](https://www.linkedin.com/in/smithaalbaek/) · `aalbaekc@gmail.com` | Zero-cookie career & engineering portfolio with 3-Door Hiring Menu, `2021–Present` background, and French Factur-X callout (WCAG 2.1 AA, strict `script-src 'none'; style-src 'self'` CSP, HTTP/3 + HSTS, RFC 9116 [`security.txt`](https://smithaalbaek.dk/.well-known/security.txt)) |
| **1-Page Profile PDFs (4 Tracks)** | [Engineering EN](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Engineering-EN.pdf) · [Automation & ERP DA](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Automation-ERP-DA.pdf) · [General EN](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf) · [General DA](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf) | Deterministic 1-page A4 profiles generated via WeasyPrint (`pdf/generate_pdf.py`, strict 1-page `pdfinfo` check) |
| **Operations, Hybrid RAG & Webhook Hub** | [hub.smithaalbaek.dk](https://hub.smithaalbaek.dk) · [EN](https://hub.smithaalbaek.dk/?lang=en) · [OpenAPI](https://hub.smithaalbaek.dk/api/docs) | Strict **TypeScript + React 19** SPA + **FastAPI** + **PostgreSQL 16 (`pgvector` HNSW `vector(768)` + Alembic)**: Multilingual INT8 CPU ONNX dense embeddings (`fastembed`, pre-baked for `read_only: true`) + `tsvector` Hybrid RRF (`k=60`) & 28-case eval harness (`28/28` passed, `98.6%` P@3, `1.000` MRR with ONNX), HMAC-SHA256 webhooks + DB `UNIQUE` idempotency + DLQ replay, per-IP `429` rate limiting, Prometheus/OTel telemetry & workflow blueprints |
| **OIOUBL / Peppol / Factur-X Invoice Auditor** | [faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk) · [EN](https://faktura.smithaalbaek.dk/?lang=en) · [FR](https://faktura.smithaalbaek.dk/?lang=fr) · [OpenAPI](https://faktura.smithaalbaek.dk/api/docs) | Trilingual (`DA / EN / FR`) auditor for OIOUBL 2.02, Peppol BIS 3.0 `<Invoice>` / `<CreditNote>` & French **Factur-X EN 16931 (UN/CEFACT CII XML + hybrid PDF/A-3 via `pypdf`)** with line-level allowances, multi-VAT (`25%` DK moms, `20%` FR TVA, declared EU rates), `Decimal` + XXE-safe `defusedxml` + read-only SQLite SQL → **e-conomic**, **Uniconta** (JSON + CSV preview), **Business Central / E-Komplet** draft schemas, n8n payload & DA/EN/FR dispute email (*courriel de réclamation*) |
| **B2B Order-Email → ERP Draft & QA** | [ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk) · [EN](https://ordre.smithaalbaek.dk/?lang=en) · [OpenAPI](https://ordre.smithaalbaek.dk/api/docs) | Messy DA/EN/FR B2B order emails (incl. EAN-13 & export pack multipliers) → structured SKU/qty/date ERP draft schemas (`e-conomic` / `Business Central` / `Uniconta`) + explicit human-in-the-loop QA flags |
| **Architecture Decision Record** | [`docs/ADR-001-architecture-tradeoffs.md`](./docs/ADR-001-architecture-tradeoffs.md) | Trade-offs behind `:memory:` read-only SQLite vs. Postgres 16 MVCC, INT8 CPU ONNX (`fastembed`) inside `512m` + `read_only: true` vs. XLM-R, Hybrid RRF (`k=60`) + Danish stemming, `Decimal` vs. `extractive-grounded` RAG, same-origin Caddy CSP, and `cap_drop: [ALL]` |
| **Enterprise Workflow Blueprints** | [`n8n`](./workflows/b2b-order-and-invoice-router.json) · [`Power Automate`](./workflows/power-automate/b2b-invoice-and-order-router.json) · [`Make.com`](./workflows/make/b2b-invoice-and-order-blueprint.json) | Importable human-in-the-loop orchestration flows calling all three live services with HMAC webhook signing & Teams/manual approval holds |
| **Cloud IaC, K8s/Helm & Observability** | [`infra/terraform/`](./infra/terraform/) · [`infra/helm/`](./infra/helm/smithaalbaek-platform/) · [`infra/observability/`](./infra/observability/) | Schema-validated **Microsoft Azure Terraform**, **Kubernetes 1.30 / Helm** (`kubeconform`-validated), and **Prometheus + Alertmanager PromQL + OpenTelemetry + Grafana** |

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
    C -->|"hub.smithaalbaek.dk /api/*"| API["ops-hub-api (FastAPI, ONNX fastembed, OTel, Prometheus)"]
    C -->|"faktura.smithaalbaek.dk"| F["faktura-auditor (FastAPI, OIOUBL/Peppol/Factur-X, Decimal, SQLite RO)"]
    C -->|"ordre.smithaalbaek.dk"| O["ordre-parser (FastAPI, QA Engine, SQLite RO)"]
    API -->|"SQLAlchemy 2.0 + psycopg3 + Alembic"| PG[("PostgreSQL 16 + pgvector HNSW + tsvector GIN")]
    F & O -->|"Clean vs. Approval Hold"| WF["Power Automate / Make / n8n"]
    WF -->|"HMAC-SHA256 + X-Idempotency-Key"| API
    H["Ubuntu 24.04 VPS (UFW, Fail2ban, Tailscale)"] -.->|"Nightly Encrypted Restic + pg_dump"| B["Off-Site Encrypted Backup"]
```

- **PostgreSQL 16 + `pgvector` HNSW + Alembic & Read-Only SQLite:** `ops-hub-api` runs SQLAlchemy 2.0 + `psycopg3` + Alembic migrations (`0001_initial` → `0002_embedding_dim_768`) against an internal-only `pgvector/pgvector:pg16` database with `tsvector` GIN lexical indexes, `pgvector` HNSW cosine similarity (`vector(768)`), `UNIQUE(idempotency_key)` concurrency safety, and automatic row-cap pruning. Stateless `faktura-auditor` and `ordre-parser` load normalized SQL schemas into `:memory:` SQLite locked via `PRAGMA query_only = ON`.
- **Hybrid Neural ONNX RAG, Danish Stemming, Prompt-Injection Guard & Automated Eval Harness:** Combines PostgreSQL `tsvector` (`simple` GIN prefix + Snowball `danish` stemming and compound/inflection normalization) with multilingual INT8 CPU ONNX dense embeddings (`fastembed`, `distiluse-base-multilingual-cased-v2`, 768-dim, pre-baked into `/opt/fastembed_cache/model` for air-gapped `read_only: true` + `512m` containers, plus deterministic 768-dim offline fallback) via **Reciprocal Rank Fusion (`RRF`, `k=60`)**, extractive citation grounding (`extractive-grounded`), deterministic prompt-injection blocking, and a checked-in 28-case benchmark (`GET /api/rag/evals`: **`28/28` passed, `98.6%` Precision@3, `1.000` MRR, `100%` grounding, `100%` injection block** under ONNX).
- **HMAC-SHA256 Webhooks, Idempotency, Rate Limiting & Dead-Letter Queue (DLQ):** Constant-time `hmac.compare_digest` verification over raw request bytes (`401` on tamper), race-tested PostgreSQL `UNIQUE` deduplication (`200 deduplicated`), persistent `JSONB` DLQ capture (`202 dlq`) with 1-click idempotent replay (`409` double-replay guard), and sliding-window per-IP `429` rate limiting.
- **Strict TypeScript + React 19 + WCAG 2.1 AA SPA:** Built with Vite 6 & Tailwind CSS (`strict: true`, `noUncheckedIndexedAccess: true`, zero `any`), served from `nginxinc/nginx-unprivileged:1.27-alpine` with zero inline scripts/styles (`script-src 'self'; style-src 'self'`), full keyboard ARIA tabs, `?lang=en|da` + DA/EN toggle, and `0px` horizontal overflow from `320px` mobile to `1280px` desktop.
- **Cloud IaC, Kubernetes Hardening & Observability-as-Code:**
  - **Validated Azure Terraform (`infra/terraform/`):** Schema-validated Azure Container Apps, Azure Database for PostgreSQL 16 Flexible Server (`public_network_access_enabled = false`, delegated VNet subnet + Private DNS Zone, enforced TLS), Key Vault RBAC + User-Assigned Managed Identity, and Log Analytics.
  - **Validated Helm & Kubernetes (`infra/helm/smithaalbaek-platform/`, `infra/k8s/`):** Pod Security Standards `restricted`, `runAsNonRoot`, `readOnlyRootFilesystem`, `cap_drop: [ALL]`, default-deny `NetworkPolicy` (Postgres `5432` reachable only from `ops-hub-api`), HPA, PDB, and `ServiceMonitor` — schema-validated against Kubernetes 1.30 via `kubeconform`.
  - **SRE Stack (`infra/observability/`):** Internal-only Prometheus `/metrics` (`403` externally at Caddy), 6 `promtool`-validated SLO alert rules, OpenTelemetry Collector pipeline, `X-Request-ID` structured JSON logs, pre-provisioned Grafana dashboard overlay, and verified nightly encrypted Restic + `pg_dump` backups.
- **6-Job DevSecOps CI Pipeline ([`.github/workflows/ci.yml`](./.github/workflows/ci.yml)):** Runs **152 automated unit/SQL/Postgres/UI tests** (`78` `ops-hub-api` + `34` `faktura-auditor` + `17` `ordre-parser` + `23` `ops-hub-ui` Vitest) + **`4/4` headless Chromium Playwright E2E suites** (**156 total automated tests**) + `ruff` & `bandit` SAST + `tsc --noEmit` + `terraform validate`, `helm lint`, `kubeconform`, and `promtool` checks on every push.

---

## Selected Upstream Open-Source Contributions

- **[`dreamshiftdev/dreamshift#9380`](https://github.com/dreamshiftdev/dreamshift/pull/9380) (Merged)** — Fixed expired `resets_at` live-usage windows overwriting active rate-limit blocks (`kit/lib/limits.mjs`, `watch.mjs` + regression test).
- **[`dreamshiftdev/dreamshift#9387`](https://github.com/dreamshiftdev/dreamshift/pull/9387) (Merged)** — Stopped Slack DM sub-thread replies from spawning duplicate `D1:<thread_ts>` Inbox conversations on sync (`kit/lib/inboxsync.mjs` + regression test).
- **[`dreamshiftdev/dreamshift#9388`](https://github.com/dreamshiftdev/dreamshift/pull/9388) (Merged)** — Ignored signed-out and duplicate (`ready: false`) account slots when folding multi-account provider `limitedUntil` rate-limit status (`server/routes/accounts.ts` + regression test).
- **[`dreamshiftdev/dreamshift#9398`](https://github.com/dreamshiftdev/dreamshift/pull/9398) (Open)** — Allowed chats on a removed secondary provider account to switch to the remaining provider of the same agent instead of `400`ing (`server/routes/tasks.ts` + regression test).
- **[`dreamshiftdev/dreamshift#9399`](https://github.com/dreamshiftdev/dreamshift/pull/9399) (Open)** — Registered a fresh OAuth client when a connector URL or auth server token endpoint changed instead of reusing stale credentials (`kit/lib/gateway.mjs` + regression test).
- **[`akretion/factur-x#118`](https://github.com/akretion/factur-x/pull/118) (Open)** — Wired `check_schematron` & `saxon_server_url` in `parse_ubl_cii_xml()` across UN/CEFACT CII & UBL 2.1 e-invoices.
- **[`delmalih/n8n-nodes-pennylane#2`](https://github.com/delmalih/n8n-nodes-pennylane/pull/2) (Open)** — Fixed issue `#1` + 11 sibling `fixedCollection` UI/runtime bugs across 10 French Pennylane accounting resources for n8n.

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

Produktionskørende ingeniør- og automatiseringsportefølje, tre interaktive applikationer og fuld Cloud/DevSecOps-infrastruktur bygget og driftet af **Calvin Smith Aalbaek** (Aarhus · **Dansk, engelsk & fransk som modersmål** · Selvstændig software- & automatiseringsudvikler, **2021–nu** — åben for **Fuldtid**, **Betalt deltid 15–25 t/u** eller **Betalt 1–2 ugers prøvesprint**):

- **[hub.smithaalbaek.dk](https://hub.smithaalbaek.dk) ([OpenAPI](https://hub.smithaalbaek.dk/api/docs)):** Tosproget (DA/EN) Operations, Hybrid RAG & Webhook Hub i strict TypeScript/React 19, FastAPI og PostgreSQL 16 (`pgvector` HNSW `vector(768)` + Alembic) med multilinguale CPU ONNX-embeddings (`fastembed`, pre-baked til `read_only: true`) + Reciprocal Rank Fusion RAG & 28-case eval-scorecard (`28/28` bestået · `98,6 %` Precision@3 · `1,000` MRR med ONNX), HMAC-SHA256 webhooks med `UNIQUE`-idempotens og Dead-Letter Queue replay samt JSON-blueprints til **Power Automate**, **Make.com** og **n8n**.
- **[faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk) ([EN](https://faktura.smithaalbaek.dk/?lang=en) · [FR](https://faktura.smithaalbaek.dk/?lang=fr) · [OpenAPI](https://faktura.smithaalbaek.dk/api/docs)):** Tresproget (`DA / EN / FR`) kontrol af OIOUBL 2.02, Peppol BIS 3.0 XML (`<Invoice>` / `<CreditNote>`) og franske **Factur-X EN 16931 (CII XML & hybrid PDF/A-3 via `pypdf`)** linje for linje mod rabataftaler og deklareret moms/TVA (`25 %` DK / `20 %` FR, `Decimal` + `defusedxml`) → **e-conomic**, **Uniconta** (JSON + CSV-preview), **Business Central / E-Komplet** kladdeskemaer, n8n-payload og DA/EN/FR reklamationsmail.
- **[ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk) ([EN](https://ordre.smithaalbaek.dk/?lang=en) · [OpenAPI](https://ordre.smithaalbaek.dk/api/docs)):** Tosproget (DA/EN) parser der konverterer ustrukturerede DA/EN/FR B2B-ordremails (inkl. EAN-13 og eksport-pakkemultiplikatorer) til ERP-ordrekladdeskemaer (`e-conomic`, `Business Central`, `Uniconta`) med deterministiske QA-flag.
- **Arkitektur ([`ADR-001`](./docs/ADR-001-architecture-tradeoffs.md)), Cloud IaC & QA:** Valideret **Azure Terraform**, **Kubernetes/Helm**, **Prometheus/OpenTelemetry/Grafana**, hærdet Ubuntu 24.04 VPS med Caddy HTTPS og krypterede Restic-backups samt 6-jobs GitHub Actions CI (`152` unit/DB/UI-tests + `4/4` Playwright E2E = `156` automatiserede tests + `ruff` + `bandit`).
- **Udvalgte eksterne Open Source-bidrag:** [`dreamshiftdev/dreamshift#9380`](https://github.com/dreamshiftdev/dreamshift/pull/9380) (**Merged** — rate-limit `resets_at` fix + regressionstest), [`dreamshiftdev/dreamshift#9387`](https://github.com/dreamshiftdev/dreamshift/pull/9387) (**Merged** — Slack DM-undertråds-dedup i `inboxsync.mjs`), [`dreamshiftdev/dreamshift#9388`](https://github.com/dreamshiftdev/dreamshift/pull/9388) (**Merged** — rate-limit-foldning for aktive konti i `accounts.ts`), [`dreamshiftdev/dreamshift#9398`](https://github.com/dreamshiftdev/dreamshift/pull/9398) (**Open** — modelskift væk fra fjernet sekundær konto i `tasks.ts`), [`dreamshiftdev/dreamshift#9399`](https://github.com/dreamshiftdev/dreamshift/pull/9399) (**Open** — ny OAuth-klientregistrering ved ændret connector-URL eller token-endpoint i `gateway.mjs`), [`akretion/factur-x#118`](https://github.com/akretion/factur-x/pull/118) (**Open** — Schematron-validering i `parse_ubl_cii_xml()` for CII & UBL 2.1) og [`delmalih/n8n-nodes-pennylane#2`](https://github.com/delmalih/n8n-nodes-pennylane/pull/2) (**Open** — fix af issue `#1` + 11 `fixedCollection`-fejl på tværs af 10 franske Pennylane n8n-ressourcer).
