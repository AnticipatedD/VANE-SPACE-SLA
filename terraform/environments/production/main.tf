terraform {
  required_version = ">= 1.7.0"

  # Configure remote Azure Blob state via -backend-config=backend.hcl for shared/production runs.
  # backend "azurerm" {}

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
}

variable "key_vault_id" {
  type        = string
  description = "Azure Resource Manager ID of an existing private Key Vault with RBAC enabled."
  default     = ""
}

variable "key_vault_key_id" {
  type        = string
  description = "Versionless HTTPS key ID of an existing Premium HSM-backed Key Vault key."
  default     = ""
}

variable "tags" {
  type        = map(string)
  description = "Resource tags applied to production telemetry resources."
  default = {
    environment = "production"
    managed_by  = "terraform"
    project     = "vane-space-sla"
  }
}

module "telemetry_prod" {
  source = "../../modules/telemetry"

  resource_group_name  = "rg-vane-space-sla-prod"
  location             = "eastus"
  name_prefix          = "vaneprod"
  storage_account_name = "vaneprodtelemetry"
  key_vault_id         = var.key_vault_id
  key_vault_key_id     = var.key_vault_key_id
  tags                 = var.tags
  environment          = "production"
}

output "production_telemetry_status" {
  value       = module.telemetry_prod.validation_id
  description = "Production telemetry deployment verification identifier"
}
