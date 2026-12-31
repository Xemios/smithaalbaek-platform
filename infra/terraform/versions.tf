terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.10"
    }
  }

  # Uncomment to enable remote encrypted state in Azure Blob Storage:
  # backend "azurerm" {
  #   resource_group_name  = "rg-smithaalbaek-tfstate"
  #   storage_account_name = "stsmithaalbaektfstate"
  #   container_name       = "tfstate"
  #   key                  = "smithaalbaek-platform.prod.tfstate"
  #   use_azuread_auth     = true
  # }
}

provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy    = false
      recover_soft_deleted_key_vaults = true
    }
    resource_group {
      prevent_deletion_if_contains_resources = true
    }
  }
}
