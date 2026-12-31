# Terraform Infrastructure as Code — Microsoft Azure (`smithaalbaek-platform`)

Modular, production-grade Terraform (`>= 1.6`, `azurerm ~> 4.10`) stack for deploying the full **smithaalbaek-platform** (`faktura-auditor`, `ordre-parser`, `ops-hub-api`, `ops-hub-ui`, and managed **PostgreSQL 16 + `pgvector`**) onto Microsoft Azure in Nordic/EU regions (`swedencentral` / `northeurope`).

## Architecture & Security Controls

```
Internet (HTTPS 443 / HTTP 80)
  └── Azure Container Apps Environment (snet-container-apps, 10.42.0.0/23)
        ├── faktura-auditor (:8000, /health)
        ├── ordre-parser    (:8000, /health)
        ├── ops-hub-ui      (:8080, /ui-health)
        └── ops-hub-api     (:8000, /health, User-Assigned Managed Identity)
              │
              │  TLS 1.2+ (sslmode=require) over Private VNet + Private DNS
              ▼
        Azure Database for PostgreSQL 16 Flexible Server (snet-postgres-private, 10.42.10.0/28)
        • public_network_access_enabled = false (ZERO 0.0.0.0/0 exposure)
        • NSG allows TCP/5432 ONLY from snet-container-apps
        • Extensions enabled: VECTOR (pgvector), PG_TRGM, UUID-OSSP
        • Automated encrypted backups (14-day retention)

Shared Platform Services:
  • Azure Key Vault (RBAC authorization, soft-delete 30d, purge protection)
  • User-Assigned Managed Identity (least-privilege Key Vault Secrets User)
  • Log Analytics Workspace (30-day structured JSON log retention)
  • Admin NSG restricts SSH (TCP/22) strictly to Tailscale CGNAT (100.64.0.0/10)
```

## Module Layout

- `versions.tf` — Terraform `>= 1.6.0`, `hashicorp/azurerm ~> 4.10`, remote backend template
- `main.tf` — Resource Group, Log Analytics Workspace, User-Assigned Managed Identity, Key Vault + RBAC, module composition
- `variables.tf` — Validated input variables (`sensitive = true` on secrets, validation blocking `0.0.0.0/0` SSH)
- `outputs.tf` — Non-secret endpoints & sensitive private Postgres FQDN
- `modules/network/` — VNet, delegated Container Apps & PostgreSQL subnets, strict NSGs, Private DNS Zone + VNet link
- `modules/postgres/` — Private PostgreSQL 16 Flexible Server, `azure.extensions = VECTOR,PG_TRGM,UUID-OSSP`, `require_secure_transport = ON`, slow-query logging
- `modules/compute/` — Azure Container Apps Environment + 4 containerized apps with HTTP liveness/readiness probes and secret references

## Validation (Zero Cloud Credentials Required)

```bash
docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/terraform:/workspace \
  -w /workspace \
  hashicorp/terraform:1.9 fmt -check -recursive

docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/terraform:/workspace \
  -w /workspace \
  hashicorp/terraform:1.9 init -backend=false

docker run --rm \
  -v /srv/apps/smithaalbaek-platform/infra/terraform:/workspace \
  -w /workspace \
  hashicorp/terraform:1.9 validate
```

## Deployment

```bash
cp terraform.tfvars.example terraform.tfvars
export TF_VAR_postgres_admin_password="<strong-secret-min-16-chars>"
export TF_VAR_webhook_hmac_secret="<strong-hmac-secret-min-24-chars>"

terraform init
terraform plan -out=tfplan
terraform apply tfplan
```
