# Helm Chart — `smithaalbaek-platform`

Production Kubernetes deployment chart for the full **smithaalbaek-platform** microservices suite (`faktura-auditor`, `ordre-parser`, `ops-hub-api`, `ops-hub-ui`, and `pgvector/pgvector:pg16`).

## Security & Reliability Hardening

- **Pod Security Standards (`restricted`)**: Namespace enforces `pod-security.kubernetes.io/enforce: restricted`.
- **Container hardening** (mirroring `docker-compose.yml`):
  - `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`
  - `capabilities: { drop: ["ALL"] }`, `seccompProfile: { type: RuntimeDefault }`
  - `automountServiceAccountToken: false`
  - Ephemeral writable `emptyDir` mounts scoped strictly to `/tmp` (and `/var/cache/nginx` for `ops-hub-ui`, `/var/run/postgresql` for `postgres`).
- **Zero-trust `NetworkPolicy`**:
  - Default-deny ingress across the namespace.
  - PostgreSQL (`5432/TCP`) allows ingress **exclusively** from `ops-hub-api` pods.
  - `/metrics` on `ops-hub-api` is scraped internally by Prometheus (`ServiceMonitor`) and intentionally **not** exposed on the public Ingress.
- **High Availability**:
  - `HorizontalPodAutoscaler` (`autoscaling/v2`) on all 4 stateless deployments.
  - `PodDisruptionBudget` (`policy/v1`, `minAvailable: 1`) on all 4 stateless deployments.
  - HTTP `livenessProbe` and `readinessProbe` on `/health` (FastAPI) and `/ui-health` (NGINX SPA), plus `pg_isready` on PostgreSQL.

## Validate Locally with Helm & Kubeconform

```bash
docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/helm:/charts \
  alpine/helm:3.16 lint /charts/smithaalbaek-platform

docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/helm:/charts \
  alpine/helm:3.16 template smithaalbaek /charts/smithaalbaek-platform \
    -f /charts/smithaalbaek-platform/values-prod.yaml \
  | docker run --rm -i ghcr.io/yannh/kubeconform:v0.6.7 \
      -kubernetes-version 1.30.0 \
      -strict \
      -ignore-missing-schemas \
      -summary
```

## Install / Upgrade

Create the required Kubernetes Secret first (or sync via External Secrets Operator / Azure Key Vault CSI Driver):

```bash
kubectl create namespace smithaalbaek-platform
kubectl -n smithaalbaek-platform create secret generic smithaalbaek-prod-secrets \
  --from-literal=postgres-password="<strong-password>" \
  --from-literal=database-url="postgresql+psycopg://ops_hub:<strong-password>@smithaalbaek-smithaalbaek-platform-postgres:5432/ops_hub" \
  --from-literal=webhook-hmac-secret="<strong-hmac-secret>"

helm upgrade --install smithaalbaek ./infra/helm/smithaalbaek-platform \
  -f ./infra/helm/smithaalbaek-platform/values-prod.yaml \
  --namespace smithaalbaek-platform
```
