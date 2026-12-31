variable "project_name" {
  description = "Short DNS-safe project identifier used across Azure resources."
  type        = string
  default     = "smithaalbaek"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,20}$", var.project_name))
    error_message = "project_name must be 3-20 lowercase alphanumeric characters or hyphens."
  }
}

variable "environment" {
  description = "Deployment environment name (dev, staging, prod)."
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "location" {
  description = "Azure region for Nordic / EU data residency (e.g., swedencentral or northeurope)."
  type        = string
  default     = "swedencentral"
}

variable "tags" {
  description = "Common governance tags applied to every Azure resource."
  type        = map(string)
  default = {
    owner       = "calvin-smith-aalbaek"
    repository  = "smithaalbaek-platform"
    managed_by  = "terraform"
    data_region = "eu-nordic"
  }
}

variable "vnet_address_space" {
  description = "CIDR block for the platform Virtual Network."
  type        = string
  default     = "10.42.0.0/16"
}

variable "app_subnet_cidr" {
  description = "Delegated subnet CIDR for Azure Container Apps Environment (minimum /23)."
  type        = string
  default     = "10.42.0.0/23"
}

variable "postgres_subnet_cidr" {
  description = "Private delegated subnet CIDR for Azure Database for PostgreSQL Flexible Server."
  type        = string
  default     = "10.42.10.0/28"
}

variable "admin_subnet_cidr" {
  description = "Restricted administration subnet CIDR (Tailscale / jump-host ingress only)."
  type        = string
  default     = "10.42.20.0/28"
}

variable "allowed_ssh_cidrs" {
  description = "CIDR blocks allowed to reach SSH (TCP/22) on admin endpoints. Defaults to Tailscale CGNAT (100.64.0.0/10); never use 0.0.0.0/0."
  type        = list(string)
  default     = ["100.64.0.0/10"]

  validation {
    condition     = !contains(var.allowed_ssh_cidrs, "0.0.0.0/0") && !contains(var.allowed_ssh_cidrs, "*")
    error_message = "allowed_ssh_cidrs must never include 0.0.0.0/0 or * — restrict SSH to Tailscale or corporate VPN CIDRs."
  }
}

variable "postgres_sku_name" {
  description = "SKU for Azure Database for PostgreSQL Flexible Server."
  type        = string
  default     = "GP_Standard_D2s_v3"
}

variable "postgres_storage_mb" {
  description = "Allocated storage in MB for PostgreSQL Flexible Server."
  type        = number
  default     = 32768
}

variable "postgres_backup_retention_days" {
  description = "Automated encrypted backup retention window in days (7-35)."
  type        = number
  default     = 14

  validation {
    condition     = var.postgres_backup_retention_days >= 7 && var.postgres_backup_retention_days <= 35
    error_message = "postgres_backup_retention_days must be between 7 and 35."
  }
}

variable "postgres_geo_redundant_backup" {
  description = "Enable geo-redundant encrypted backups for PostgreSQL."
  type        = bool
  default     = false
}

variable "postgres_admin_username" {
  description = "PostgreSQL administrator login name."
  type        = string
  default     = "ops_hub_admin"
}

variable "postgres_admin_password" {
  description = "PostgreSQL administrator password (supplied via TF_VAR_postgres_admin_password or CI secret)."
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.postgres_admin_password) >= 16
    error_message = "postgres_admin_password must be at least 16 characters."
  }
}

variable "postgres_database_name" {
  description = "Application database name for ops-hub-api."
  type        = string
  default     = "ops_hub"
}

variable "webhook_hmac_secret" {
  description = "HMAC-SHA256 shared secret for webhook signature verification in ops-hub-api."
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.webhook_hmac_secret) >= 24
    error_message = "webhook_hmac_secret must be at least 24 characters."
  }
}

variable "llm_provider" {
  description = "RAG answer provider mode (deterministic | gemini | openai)."
  type        = string
  default     = "deterministic"
}

variable "faktura_image" {
  description = "Container image reference for faktura-auditor."
  type        = string
  default     = "ghcr.io/xemios/smithaalbaek-faktura-auditor:1.0.0"
}

variable "ordre_image" {
  description = "Container image reference for ordre-parser."
  type        = string
  default     = "ghcr.io/xemios/smithaalbaek-ordre-parser:1.0.0"
}

variable "ops_hub_api_image" {
  description = "Container image reference for ops-hub-api."
  type        = string
  default     = "ghcr.io/xemios/smithaalbaek-ops-hub-api:1.0.0"
}

variable "ops_hub_ui_image" {
  description = "Container image reference for ops-hub-ui."
  type        = string
  default     = "ghcr.io/xemios/smithaalbaek-ops-hub-ui:1.0.0"
}

variable "log_retention_days" {
  description = "Log Analytics workspace retention period in days."
  type        = number
  default     = 30
}
