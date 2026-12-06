terraform {
  required_version = ">= 1.5.0"

  # Configurable remote backend configuration (Item 03)
  # Override via backend config file or -backend-config CLI args during deployment pipeline
  backend "azurerm" {
    resource_group_name  = "rg-vane-space-sla-tfstate"
    storage_account_name = "stvane-spacesla-tfstate"
    container_name       = "tfstate"
    key                  = "production/terraform.tfstate"
  }

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2.3"
    }
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0.2"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.116.0"
    }
  }
}

provider "null" {}

provider "docker" {}

provider "azurerm" {
  features {}
}

# Root Telemetry Module Execution (Fixed reference binding)
module "root_telemetry" {
  source      = "./modules/telemetry"
  environment = "production"
}

# Pinned immutable container image for deterministic deployments
resource "docker_image" "nginx" {
  name         = "docker.mirror.hashicorp.services/nginx:1.27.3-alpine"
  keep_locally = true
}

resource "docker_container" "nginx" {
  image = docker_image.nginx.image_id
  name  = "vane-space-sla-gateway"
  ports {
    internal = 80
    external = 8000
  }
}

# Aligned output references matching declared module name
output "telemetry_validation_status" {
  value       = module.root_telemetry.validation_id
  description = "Active deployment validation identifier from telemetry module"
}

output "nginx_container_name" {
  value       = docker_container.nginx.name
  description = "Name of the provisioned NGINX tutorial container"
}
