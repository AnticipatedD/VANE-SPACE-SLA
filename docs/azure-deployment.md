# Azure Deployment

`VANE-SPACE-SLA` keeps its Python, Rust, and JavaScript application core separate from its optional Azure infrastructure. CI validates the Terraform configuration and runs mocked tests; it does not provision or mutate live cloud resources.

---

## What Terraform Provisions

- A dedicated Azure resource group (`azurerm_resource_group`).
- A Standard Azure Storage account (`azurerm_storage_account`) with HTTPS-only transport, TLS 1.2 minimum, infrastructure encryption, geo-redundant replication by default, blob versioning, soft-delete retention, no anonymous container access, shared-key access disabled (`shared_access_key_enabled = false`), and public network access disabled (`public_network_access_enabled = false`).
- A private blob container and a Blob private endpoint with a private DNS zone and VNet link.
- A dedicated VNet, subnet, and NSG for the Blob private endpoint.
- A user-assigned managed identity (`azurerm_user_assigned_identity`) and RBAC assignment (`Key Vault Crypto Service Encryption User`) connecting the Storage account to a customer-managed Key Vault key.
- Queue read/write/delete analytics logging and Blob read/write/delete diagnostic logs routed to Log Analytics (`azurerm_monitor_diagnostic_setting`).
- A Log Analytics workspace (`azurerm_log_analytics_workspace`) and workspace-based Application Insights (`azurerm_application_insights`).

---

## Bring-Your-Own Key Vault Prerequisite

The telemetry module intentionally does not create or expose an Azure Key Vault. Supply an existing private Azure Key Vault and a **versionless** key URL via `key_vault_id` and `key_vault_key_id`. The vault must meet all of the following requirements:

- Have RBAC authorization enabled and a private endpoint.
- Use the **Premium** SKU and an **HSM-backed RSA key**.
- Have purge protection and soft delete enabled.
- Have a key expiry date configured.
- Be reachable from the deployment runner during `terraform apply`.

The module grants its user-assigned identity the `Key Vault Crypto Service Encryption User` role and attaches the supplied key to the Storage account. Keep the Key Vault private—do not enable public network access to work around CI or runner reachability, and run `apply` from a self-hosted runner or administrator workstation with private network access to the vault.

---

## Prerequisites

- **Terraform:** `>= 1.7.5` (matches `>= 1.7.0` module constraints and modern CLI behavior).
- **Azure CLI:** Authenticated to the target subscription (`az login`).
- **IAM / RBAC Permissions:** Rights to create resource groups, storage accounts, managed identities, role assignments, private endpoints, private DNS zones, VNets, subnets, NSGs, Log Analytics workspaces, and Application Insights.
- **Pre-existing Key Vault:** Private Key Vault with an HSM-backed RSA key satisfying the requirements above.
- **Storage Account Name:** Globally unique, 3–24 characters, lowercase letters and digits only.

---

## Remote State & Initialization

`terraform/environments/production` defaults to local state unless configured with a remote backend. Before team or production deployments, configure an Azure Storage remote backend with encryption, versioning, restricted RBAC, and state locking (`backend.hcl` is gitignored and supplied per environment):

```bash
az login
az account set --subscription "<YOUR_SUBSCRIPTION_ID>"

# Initialize production environment (with optional remote backend config)
terraform -chdir=terraform/environments/production init \
  -backend-config="backend.hcl"
```

Example `backend.hcl` (do not commit secrets or environment-specific state paths if templated per pipeline): 
```
resource_group_name  = "<TFSTATE_RESOURCE_GROUP>"
storage_account_name = "<TFSTATE_STORAGE_ACCOUNT>"
container_name       = "tfstate"
key                  = "vane-space-sla/production/terraform.tfstate"
```

## Plan & Apply Workflow
1. Review Execution Plan 
```
terraform -chdir=terraform/environments/production plan \
  -var="location=<AZURE_REGION>" \
  -var="storage_account_name=<UNIQUE_STORAGE_ACCOUNT_NAME>" \
  -var="key_vault_id=<KEY_VAULT_RESOURCE_ID>" \
  -var="key_vault_key_id=<VERSIONLESS_HSM_KEY_URL>" \
  -out=tfplan
``` 

Review every planned resource and estimated Azure cost before applying. Geo-redundant storage, private endpoints, Key Vault HSM operations, diagnostic log ingestion, and Log Analytics retention incur ongoing Azure charges. A `plan` does not modify cloud resources.

2. Apply After Review 
```
terraform -chdir=terraform/environments/production apply tfplan
``` 

>**State & Secret Hygiene**: *Terraform state and plan files may contain sensitive metadata or resource identifiers. Never commit `.tfstate`, `.tfstate.*`, `tfplan`, credentials, or connection strings to Git.* 


# CI Validation & Local Workflows
Terraform & IaC Checks in CI
The CI pipeline validates Terraform formatting `(terraform fmt -check -recursive terraform/)`, runs offline initialization and schema validation `(terraform init -backend=false and terraform validate)`, runs static/security checks `(tflint, trivy / checkov)`, and executes mocked/unit tests without requiring Azure credentials.

# Local Container Workflow
The root docker-compose.yml runs the local test suite in a container and does not expose a production HTTP endpoint.


---

### Key Updates Applied
1. **Remote State Guidance:** Added a clear `backend.hcl` initialization pattern alongside the warning against committing state/plan files or relying on local state for multi-user/production runs.
2. **Saved Plan Artifact (`tfplan`):** Updated the plan-to-apply flow so `terraform apply tfplan` executes the exact reviewed plan rather than re-evaluating unpinned variables.
3. **CI Pipeline Alignment:** Aligned the CI validation section with the formatting, offline validation, linting, and security scan steps in `.github/workflows/ci.yml`.

—

Copyright © 2026 VANE-SPACE-SLA Project Administrative Pipelines & Founder Mr. MD ABUL HOSSAIN. All Rights Reserved.
