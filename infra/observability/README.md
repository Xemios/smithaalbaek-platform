# Observability & SRE Stack (`infra/observability/`)

Observability-as-Code stack for **smithaalbaek-platform**, aligned 1:1 with the Prometheus metrics and OpenTelemetry spans exported by `ops-hub-api` (`:8000/metrics`, kept strictly internal behind Caddy/Ingress).

## Components

- [`prometheus.yml`](./prometheus.yml) — Scrapes `ops-hub-api:8000/metrics`, `otel-collector:8889`, and HTTP `/health` endpoints via `blackbox-exporter`.
- [`alert-rules.yml`](./alert-rules.yml) — Production PromQL SLO alerts:
  - `OpsHubHigh5xxErrorRate` (`> 5%` for 5m, critical)
  - `OpsHubRagHighLatencyP95` (Hybrid RAG p95 `> 500ms` for 5m, warning)
  - `OpsHubWebhookDLQPending` (`opshub_dlq_pending > 0` for 5m, warning)
  - `OpsHubPostgresDown` (`opshub_db_up == 0` for 1m, critical)
  - `OpsHubServiceDown` (`up{job="ops-hub-api"} == 0` for 1m, critical)
  - `OpsHubWebhookAuthRejectionSpike` (HMAC 401 rejection spike, warning)
- [`otel-collector-config.yaml`](./otel-collector-config.yaml) — OpenTelemetry Collector Contrib pipeline (`otlp` gRPC/HTTP receiver → `memory_limiter` + `batch` processors → `prometheus` + `debug` exporters).
- [`grafana/dashboards/smithaalbaek-ops-overview.json`](./grafana/dashboards/smithaalbaek-ops-overview.json) — Pre-provisioned Grafana dashboard covering RED HTTP metrics, Hybrid RAG latency & outcomes (`answered` / `no_context` / `injection_blocked`), Webhook delivery outcomes (`processed` / `deduplicated` / `dlq` / `replayed` / `rejected`), and PostgreSQL health.
- [`docker-compose.observability.yml`](./docker-compose.observability.yml) — Optional local overlay keeping production `docker-compose.yml` lean.

## Running Locally with the Platform

```bash
docker compose \
  -f docker-compose.yml \
  -f infra/observability/docker-compose.observability.yml \
  up -d
```

Then open:
- **Grafana**: `http://127.0.0.1:3000` (auto-loads *Smith Aalbaek Platform — Ops Hub SRE Overview*)
- **Prometheus**: `http://127.0.0.1:9090`

## Validation Commands

```bash
docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/observability:/etc/prometheus:ro \
  --entrypoint promtool \
  prom/prometheus:v2.55.1 check config /etc/prometheus/prometheus.yml

docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/observability:/etc/prometheus:ro \
  --entrypoint promtool \
  prom/prometheus:v2.55.1 check rules /etc/prometheus/alert-rules.yml

python3 -m json.tool /srv/apps/smithaalbaek-platform/infra/observability/grafana/dashboards/smithaalbaek-ops-overview.json > /dev/null
```
