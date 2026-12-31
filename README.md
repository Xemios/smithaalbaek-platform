# smithaalbaek.dk — Workflow Automation, E-Invoicing & ERP Integration Platform

[![CI — Tests & Security Checks](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Xemios/smithaalbaek-platform/actions/workflows/ci.yml)

Production-hosted portfolio, two live Danish SME back-office automation apps, and an executed `n8n` webhook routing workflow built and operated by **Calvin Smith Aalbaek** (Aarhus, Denmark).

> **Zero real customer data:** Both live services run on **100% synthetic Danish test data**, store zero user inputs, and run in isolated non-root, read-only Docker containers behind Caddy HTTPS.

---

## Live Endpoints & One-Page Profiles

| Service / Asset | Live URL | Highlights |
| --- | --- | --- |
| **Portfolio (Danish / English)** | [smithaalbaek.dk](https://smithaalbaek.dk) · [/en/](https://smithaalbaek.dk/en/) | Zero-cookie landing page (WCAG 2.1 AA, strict CSP, HTTP/3 + HSTS) |
| **1-Page Profile PDF (EN / DA)** | [English PDF](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profile-and-Projects-EN.pdf) · [Danish PDF](https://smithaalbaek.dk/Calvin-Smith-Aalbaek-Profil-og-Projekter.pdf) | Project-first 1-page A4 overview generated via WeasyPrint |
| **OIOUBL / Peppol XML Invoice Auditor** | [faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk) · [OpenAPI](https://faktura.smithaalbaek.dk/api/docs) | OIOUBL 2.02 & Peppol BIS 3.0 XML line-by-line audit (`Decimal` + `defusedxml`) → e-conomic draft JSON, n8n webhook & dispute mail |
| **B2B Order-Email → ERP Draft & QA** | [ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk) · [OpenAPI](https://ordre.smithaalbaek.dk/api/docs) | Messy Danish B2B order emails → structured SKU/qty/date ERP draft JSON (`e-conomic` / `Business Central` / `Uniconta`) + explicit QA flags |
| **Executed n8n 2-Track Router** | [workflows/b2b-order-and-invoice-router.json](./workflows/b2b-order-and-invoice-router.json) | Live-tested n8n workflow routing clean drafts vs. human-in-the-loop QA / dispute holds |

---

## Live-Executed n8n Workflow (Human-in-the-Loop Routing)

Import [`workflows/b2b-order-and-invoice-router.json`](./workflows/b2b-order-and-invoice-router.json) into any n8n instance and click **Test workflow** — both tracks execute directly against the live synthetic-data APIs without credentials:

![Executed 2-track n8n workflow calling ordre.smithaalbaek.dk and faktura.smithaalbaek.dk](./workflows/n8n-workflow-screenshot.png)

---

## Architecture & Security Hygiene

```mermaid
flowchart LR
    U[Browser / n8n Webhook] -->|HTTPS HTTP/3 + HSTS + CSP| C[Caddy Reverse Proxy]
    C -->|Static files| W["/srv/www/smithaalbaek.dk (DA + EN + PDFs)"]
    C -->|127.0.0.1:8101| F["faktura-auditor (FastAPI, non-root, read-only)"]
    C -->|127.0.0.1:8102| O["ordre-parser (FastAPI, non-root, read-only)"]
    F -->|Clean vs. Disputed| N["n8n Approval / Dispute Hold"]
    O -->|Clean vs. QA Flagged| N
    H["Ubuntu 24.04 VPS (SSH key-only, UFW, Fail2ban, Tailscale)"] -.->|Nightly encrypted Restic| B["Off-site Encrypted Backup"]
```

- **Normalized read-only SQLite SQL master data:** Both services load checked-in normalized SQL schemas (`app/sql/schema.sql`, `app/sql/seed.sql`) with `FOREIGN KEY` constraints, indexes, and parameterized `JOIN` / `GROUP BY` queries (`/api/agreement/summary`, `/api/catalog/summary`), locked read-only via `PRAGMA query_only = ON` in memory so `read_only: true` containers stay immutable and zero user inputs are stored.
- **Deterministic financial & XML safety:** Exact `decimal.Decimal` arithmetic (zero float drift, zero blind LLM math on invoice totals), XXE-hardened XML parsing via `defusedxml`, 512 KB XML upload cap (`413` on `/api/audit/upload`), and Pydantic v2 max-length validation (`512 KB` / `64 KB`) on JSON endpoints.
- **Container & host hardening:** Non-root container user (`app`), `read_only: true` root filesystem with `/tmp` tmpfs, `no-new-privileges:true`, `cap_drop: [ALL]`, memory/CPU/PIDs limits, loopback-only port bindings (`127.0.0.1:8101` / `8102`), built-in `/health` Docker healthchecks, UFW + Fail2ban + Tailscale, and automated nightly encrypted Restic off-site backups.
- **Strict web security & accessibility:** Caddy automatic TLS (HTTP/2 & HTTP/3), HSTS (`includeSubDomains`), strict `Content-Security-Policy` (`script-src 'self'` / `'none'` on static landing), `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, semantic HTML, skip-links, keyboard focus, and WCAG 2.1 AA contrast.
- **Automated unit, SQL & Playwright E2E testing:** Full `pytest` unit/SQL suites (XML auditing, XXE rejection, VAT/discount edge cases, Danish order parsing, parameterized SQL injection safety, read-only enforcement) plus headless Chromium Playwright browser E2E tests ([e2e/test_browser_e2e.py](./e2e/test_browser_e2e.py)) — run automatically on every push via [GitHub Actions CI](./.github/workflows/ci.yml).

---

## Local Development & Testing

```bash
# Run automated unit & SQL test suites for both services
cd apps/faktura-auditor && pytest -v
cd ../ordre-parser && pytest -v

# Run Playwright Chromium browser E2E tests (local or live with E2E_LIVE=1)
cd ../.. && pytest -v e2e/test_browser_e2e.py

# Build and start both containers locally
docker compose up -d --build
curl -sf http://127.0.0.1:8101/health
curl -sf http://127.0.0.1:8102/health
```

---

## Dansk oversigt

Produktionskørende portefølje og to interaktive danske SMV-demoer bygget af **Calvin Smith Aalbaek** (Aarhus — tilgængelig for fuldtid remote/hybrid, lønnet deltid, projektansættelse eller afgrænset betalt pilot):

- **[faktura.smithaalbaek.dk](https://faktura.smithaalbaek.dk):** Kontrollerer danske OIOUBL 2.02 / Peppol BIS 3.0 XML-grossistfakturaer linje for linje mod rabataftaler og 25 % moms (eksakt `Decimal`-regning og `defusedxml`) → eksporterer e-conomic leverandørkladde JSON, n8n webhook og dansk reklamationsmail.
- **[ordre.smithaalbaek.dk](https://ordre.smithaalbaek.dk):** Konverterer rodede danske B2B-ordremails til strukturerede ERP-ordrekladder (`e-conomic`, `Business Central`, `Uniconta`) med tydelige QA-flag før oprettelse.
- **Kvalitet & drift:** Hærdet Ubuntu 24.04 VPS, Docker Compose (non-root read-only), Caddy HTTPS, krypterede natlige off-site backups, automatisk GitHub Actions CI og WCAG 2.1 AA.
