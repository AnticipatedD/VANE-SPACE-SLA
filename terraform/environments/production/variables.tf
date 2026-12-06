variable "resource_group_name" {
  description = "Azure resource group for the production telemetry stack."
  type        = string
  default     = "rg-vane-space-sla-prod"

  validation {
    condition     = length(trimspace(var.resource_group_name)) >= 1 && length(var.resource_group_name) <= 90
    error_message = "resource_group_name must be between 1 and 90 characters."
  }
}

variable "location" {
  description = "Azure region for production resources."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.location)) && length(var.location) >= 2
    error_message = "location must be a valid lowercase Azure region identifier."
  }
}

variable "name_prefix" {
  description = "Lowercase prefix for Azure resource names."
  type        = string
  default     = "vane-space-sla"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,18}$", var.name_prefix))
    error_message = "name_prefix must be 3-18 lowercase letters, digits, or hyphens."
  }
}

variable "storage_account_name" {
  description = "Globally unique 3-24 character Azure Storage account name."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.storage_account_name))
    error_message = "storage_account_name must contain 3-24 lowercase letters and digits only."
  }
}

variable "storage_replication_type" {
  description = "Storage replication tier."
  type        = string
  default     = "GRS"

  validation {
    condition     = contains(["LRS", "ZRS", "GRS", "RAGRS", "GZRS", "RAGZRS"], var.storage_replication_type)
    error_message = "Choose a supported Azure Storage replication type."
  }
}

variable "blob_retention_days" {
  description = "Soft-delete retention for telemetry blobs and containers."
  type        = number
  default     = 30

  validation {
    condition     = var.blob_retention_days >= 1 && var.blob_retention_days <= 365
    error_message = "blob_retention_days must be between 1 and 365."
  }
}

variable "log_retention_days" {
  description = "Log Analytics retention in days."
  type        = number
  default     = 30

  validation {
    condition     = var.log_retention_days >= 30 && var.log_retention_days <= 730
    error_message = "log_retention_days must be between 30 and 730."
  }
}

variable "key_vault_id" {
  description = "Azure Resource Manager ID of an existing private Key Vault with RBAC enabled."
  type        = string

  validation {
    condition     = can(regex("^/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\\.KeyVault/vaults/[^/]+$", var.key_vault_id))
    error_message = "key_vault_id must be a valid Azure Key Vault resource ID."
  }
}

variable "key_vault_key_id" {
  description = "Versionless HTTPS key ID of an existing Premium HSM-backed Key Vault key with an expiry date."
  type        = string

  validation {
    condition     = can(regex("^https://[^/]+\\.vault\\.azure\\.net/keys/[^/]+$", var.key_vault_key_id))
    error_message = "key_vault_key_id must be a versionless Key Vault key URL (https://<vault>.vault.azure.net/keys/<key-name>)."
  }
}

variable "tags" {
  description = "Tags applied to all Azure resources."
  type        = map(string)
  default = {
    application = "VANE-SPACE-SLA"
    environment = "production"
    managed_by  = "terraform"
  }
}
