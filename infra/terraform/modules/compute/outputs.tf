output "environment_default_domain" {
  value = azurerm_container_app_environment.this.default_domain
}

output "service_fqdns" {
  value = {
    faktura_auditor = azurerm_container_app.faktura_auditor.ingress[0].fqdn
    ordre_parser    = azurerm_container_app.ordre_parser.ingress[0].fqdn
    ops_hub_api     = azurerm_container_app.ops_hub_api.ingress[0].fqdn
    ops_hub_ui      = azurerm_container_app.ops_hub_ui.ingress[0].fqdn
  }
}
