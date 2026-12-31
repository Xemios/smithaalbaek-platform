output "server_id" {
  value = azurerm_postgresql_flexible_server.this.id
}

output "fqdn" {
  value     = azurerm_postgresql_flexible_server.this.fqdn
  sensitive = true
}

output "database_name" {
  value = azurerm_postgresql_flexible_server_database.ops_hub.name
}
