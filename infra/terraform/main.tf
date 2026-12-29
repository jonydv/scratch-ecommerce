# The test environment (docs/adr/0010). Production will be a separate project.

terraform {
  required_version = "~> 1.17"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
  }

  # The bucket is given at `terraform init`. See infra/README.md.
  backend "gcs" {
    prefix = "test"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

data "google_project" "current" {}

locals {
  services = [
    "artifactregistry.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "cloudscheduler.googleapis.com",
    "cloudtasks.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "sts.googleapis.com",
  ]

  # Cloud Run gives every service a predictable address, known before it exists.
  api_url = "https://store-api-${data.google_project.current.number}.${var.region}.run.app"
  web_url = "https://store-web-${data.google_project.current.number}.${var.region}.run.app"

  # Stands in until the first deployment puts the real images.
  placeholder_service = "us-docker.pkg.dev/cloudrun/container/hello"
  placeholder_job     = "us-docker.pkg.dev/cloudrun/container/job"
}

resource "google_project_service" "enabled" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}

resource "google_artifact_registry_repository" "images" {
  repository_id = "store"
  format        = "DOCKER"
  location      = var.region

  # Only the latest images are kept, to stay within the free storage.
  cleanup_policies {
    id     = "keep-latest"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }
  cleanup_policies {
    id     = "delete-old"
    action = "DELETE"
    condition {
      older_than = "604800s"
    }
  }

  depends_on = [google_project_service.enabled]
}
