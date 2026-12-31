# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in this repository or its deployed services, please report it responsibly via email:

- **Contact:** `aalbaekc@gmail.com`
- **Subject line:** `[SECURITY] smithaalbaek-platform — <short summary>`
- **Response target:** Acknowledgement within 2 business days, with triage updates as the issue is investigated and resolved.

Please include enough detail to reproduce the finding (affected endpoint or file, steps to reproduce, and potential impact). Please avoid destructive testing, denial-of-service attempts, or automated high-volume scanning against live endpoints.

## Scope

In scope:
- Source code and configuration in this repository (`apps/faktura-auditor`, `apps/ordre-parser`, `apps/ops-hub-api`, `apps/ops-hub-ui`, `infra/`, `.github/`)
- Deployed demo endpoints:
  - `https://smithaalbaek.dk`
  - `https://faktura.smithaalbaek.dk`
  - `https://ordre.smithaalbaek.dk`
  - `https://hub.smithaalbaek.dk`

Out of scope:
- Third-party hosting, DNS, or email providers
- Social engineering or physical attacks
- Findings that rely solely on public demo data being visible by design

## Synthetic Demo Data Notice

All deployed applications run with **100% synthetic demo data**. No real customer personal data, invoices, purchase orders, or production credentials are stored in the live demo database or repository.

## Hardening Summary

### Container Runtime (`docker-compose.yml`)
- **Non-root users:** All Python services run as unprivileged `USER app`; `ops-hub-ui` uses `nginxinc/nginx-unprivileged:1.27-alpine` on port `8080`.
- **Read-only filesystems:** All four application containers run with `read_only: true` and minimal `tmpfs` mounts (`/tmp`, plus `/var/cache/nginx` for `ops-hub-ui`).
- **Dropped capabilities:** All four application containers set `cap_drop: [ALL]`.
- **Privilege restrictions:** All five containers (including PostgreSQL) enforce `security_opt: [no-new-privileges:true]`.
- **Resource & network isolation:** Containers enforce `pids_limit`, `mem_limit`, and `cpus` limits. Application ports bind exclusively to `127.0.0.1` (`8101–8104`), and PostgreSQL exposes no host port.
- **Healthchecks:** Every container defines an explicit healthcheck with restart policy `unless-stopped`.

### Edge / Reverse Proxy (Caddy)
- **TLS & HSTS:** Automatic HTTPS with `Strict-Transport-Security: max-age=31536000; includeSubDomains` and `Server` header removal across all hosts.
- **Browser security headers:** `X-Content-Type-Options: nosniff` across all hosts, plus strict CSP (`default-src 'self'; script-src 'none'`), `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy` on `smithaalbaek.dk`.
- **Request size limits:** Enforced per route (`1MB` on `faktura`, `256KB` on `ordre`, `512KB` on `hub`).
- **Internal endpoint protection:** `/metrics*` returns `403 Forbidden` at the edge on `hub.smithaalbaek.dk`.

### CI/CD, Supply Chain & Backups
- **Dependabot:** Weekly updates configured in `.github/dependabot.yml` for `pip`, `npm`, `docker`, and `github-actions`.
- **CI checks:** Unit tests across all apps, `ruff` linting, `bandit` SAST (`ops-hub-api`), TypeScript typechecking, Terraform/Helm/`kubeconform`/`promtool` validation, and headless Playwright E2E tests.
- **Backups:** Automated encrypted off-site Restic backups covering host configuration and streaming PostgreSQL `pg_dump` snapshots, with repository integrity checks (`restic check`).
