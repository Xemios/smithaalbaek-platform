data "azurerm_client_config" "current" {}

locals {
  name_prefix = "${var.project_name}-${var.environment}"
  common_tags = merge(var.tags, {
    environment = var.environment
    project     = var.project_name
  })
}

resource "azurerm_resource_group" "platform" {
  name     = "rg-${local.name_prefix}"
  location = var.location
  tags     = local.common_tags
}

resource "azurerm_log_analytics_workspace" "platform" {
  name                = "law-${local.name_prefix}"
  location            = azurerm_resource_group.platform.location
  resource_group_name = azurerm_resource_group.platform.name
  sku                 = "PerGB2018"
  retention_in_days   = var.log_retention_days
  tags                = local.common_tags
}

resource "azurerm_user_assigned_identity" "workload" {
  name                = "id-${local.name_prefix}-apps"
  location            = azurerm_resource_group.platform.location
  resource_group_name = azurerm_resource_group.platform.name
  tags                = local.common_tags
}

resource "azurerm_key_vault" "platform" {
  name                          = "kv-${replace(local.name_prefix, "-", "")}-01"
  location                      = azurerm_resource_group.platform.location
  resource_group_name           = azurerm_resource_group.platform.name
  tenant_id                     = data.azurerm_client_config.current.tenant_id
  sku_name                      = "standard"
  rbac_authorization_enabled    = true
  soft_delete_retention_days    = 30
  purge_protection_enabled      = true
  public_network_access_enabled = true
  tags                          = local.common_tags
}

resource "azurerm_role_assignment" "workload_kv_secrets_user" {
  scope                = azurerm_key_vault.platform.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.workload.principal_id
}

module "network" {
  source = "./modules/network"

  name_prefix          = local.name_prefix
  location             = azurerm_resource_group.platform.location
  resource_group_name  = azurerm_resource_group.platform.name
  vnet_address_space   = var.vnet_address_space
  app_subnet_cidr      = var.app_subnet_cidr
  postgres_subnet_cidr = var.postgres_subnet_cidr
  admin_subnet_cidr    = var.admin_subnet_cidr
  allowed_ssh_cidrs    = var.allowed_ssh_cidrs
  tags                 = local.common_tags
}

module "postgres" {
  source = "./modules/postgres"

  name_prefix           = local.name_prefix
  location              = azurerm_resource_group.platform.location
  resource_group_name   = azurerm_resource_group.platform.name
  delegated_subnet_id   = module.network.postgres_subnet_id
  private_dns_zone_id   = module.network.postgres_private_dns_zone_id
  dns_vnet_link_id      = module.network.postgres_dns_vnet_link_id
  sku_name              = var.postgres_sku_name
  storage_mb            = var.postgres_storage_mb
  backup_retention_days = var.postgres_backup_retention_days
  geo_redundant_backup  = var.postgres_geo_redundant_backup
  admin_username        = var.postgres_admin_username
  admin_password        = var.postgres_admin_password
  database_name         = var.postgres_database_name
  tags                  = local.common_tags
}

module "compute" {
  source = "./modules/compute"

  name_prefix                = local.name_prefix
  location                   = azurerm_resource_group.platform.location
  resource_group_name        = azurerm_resource_group.platform.name
  app_subnet_id              = module.network.app_subnet_id
  log_analytics_workspace_id = azurerm_log_analytics_workspace.platform.id
  managed_identity_id        = azurerm_user_assigned_identity.workload.id
  managed_identity_client_id = azurerm_user_assigned_identity.workload.client_id
  postgres_fqdn              = module.postgres.fqdn
  postgres_database_name     = module.postgres.database_name
  postgres_admin_username    = var.postgres_admin_username
  postgres_admin_password    = var.postgres_admin_password
  webhook_hmac_secret        = var.webhook_hmac_secret
  llm_provider               = var.llm_provider
  faktura_image              = var.faktura_image
  ordre_image                = var.ordre_image
  ops_hub_api_image          = var.ops_hub_api_image
  ops_hub_ui_image           = var.ops_hub_ui_image
  tags                       = local.common_tags
}
