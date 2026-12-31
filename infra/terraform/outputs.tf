output "resource_group_name" {
  description = "Azure Resource Group containing the platform."
  value       = azurerm_resource_group.platform.name
}

output "vnet_id" {
  description = "Virtual Network resource ID."
  value       = module.network.vnet_id
}

output "key_vault_uri" {
  description = "Azure Key Vault URI for secret management."
  value       = azurerm_key_vault.platform.vault_uri
}

output "log_analytics_workspace_id" {
  description = "Central Log Analytics Workspace resource ID."
  value       = azurerm_log_analytics_workspace.platform.id
}

output "postgres_private_fqdn" {
  description = "Private FQDN of the PostgreSQL 16 + pgvector Flexible Server (reachable only inside the VNet)."
  value       = module.postgres.fqdn
  sensitive   = true
}

output "container_app_environment_domain" {
  description = "Default domain for the Azure Container Apps Environment."
  value       = module.compute.environment_default_domain
}

output "service_endpoints" {
  description = "HTTPS ingress FQDNs for the deployed platform microservices."
  value       = module.compute.service_fqdns
}
