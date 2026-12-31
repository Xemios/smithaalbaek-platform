# Static Kubernetes Manifests (`infra/k8s/`)

This directory holds a Kustomize-ready static YAML snapshot rendered from the Helm chart at [`../helm/smithaalbaek-platform/`](../helm/smithaalbaek-platform/) using production values (`values-prod.yaml`).

## Files

- `rendered-manifests.yaml` — All 25 Kubernetes manifests (`Namespace`, 4 `Deployment`s, 1 `StatefulSet` for PostgreSQL 16 + `pgvector`, 5 `Service`s, 1 `Ingress`, 4 `HorizontalPodAutoscaler`s, 4 `PodDisruptionBudget`s, 4 `NetworkPolicy`s, and 1 `ServiceMonitor`).
- `kustomization.yaml` — Kustomize wrapper for GitOps workflows (Argo CD / Flux / `kubectl apply -k`).

## Regenerating the Snapshot from Helm

```bash
helm template smithaalbaek ./infra/helm/smithaalbaek-platform \
  -f ./infra/helm/smithaalbaek-platform/values-prod.yaml \
  > ./infra/k8s/rendered-manifests.yaml
```

## Schema Validation (Kubernetes 1.30, Strict)

```bash
docker run --rm -i ghcr.io/yannh/kubeconform:v0.6.7 \
  -kubernetes-version 1.30.0 \
  -strict \
  -ignore-missing-schemas \
  -summary < ./infra/k8s/rendered-manifests.yaml
```

## Applying to a Cluster

Ensure the `smithaalbaek-prod-secrets` Secret exists in namespace `smithaalbaek-platform` (via External Secrets Operator, Azure Key Vault CSI Driver, or `kubectl create secret`), then apply:

```bash
kubectl apply -k ./infra/k8s/
```
