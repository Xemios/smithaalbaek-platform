variable "name_prefix" {
  type = string
}

variable "location" {
  type = string
}

variable "resource_group_name" {
  type = string
}

variable "app_subnet_id" {
  type = string
}

variable "log_analytics_workspace_id" {
  type = string
}

variable "managed_identity_id" {
  type = string
}

variable "managed_identity_client_id" {
  type = string
}

variable "postgres_fqdn" {
  type      = string
  sensitive = true
}

variable "postgres_database_name" {
  type = string
}

variable "postgres_admin_username" {
  type = string
}

variable "postgres_admin_password" {
  type      = string
  sensitive = true
}

variable "webhook_hmac_secret" {
  type      = string
  sensitive = true
}

variable "llm_provider" {
  type = string
}

variable "faktura_image" {
  type = string
}

variable "ordre_image" {
  type = string
}

variable "ops_hub_api_image" {
  type = string
}

variable "ops_hub_ui_image" {
  type = string
}

variable "tags" {
  type = map(string)
}
