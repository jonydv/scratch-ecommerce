resource "google_service_account" "api" {
  account_id = "store-api"
}

resource "google_service_account" "web" {
  account_id = "store-web"
}

# Identity of the calls that Cloud Tasks and Cloud Scheduler make to the API.
resource "google_service_account" "tasks" {
  account_id = "store-tasks"
}

locals {
  api_env = {
    APP_ENV            = "staging"
    SITE_URL           = local.web_url
    EMAIL_FROM         = var.email_from
    GOOGLE_CLIENT_ID   = var.google_client_id
    CLOUD_TASKS_QUEUE  = google_cloud_tasks_queue.events.id
    TASKS_CALLER_EMAIL = google_service_account.tasks.email
    API_PUBLIC_URL     = local.api_url
    # Talo's sandbox: this is the test environment.
    TALO_API_BASE_URL         = "https://sandbox-api.talo.com.ar"
    TALO_USER_ID              = var.talo_user_id
    STORE_NOTIFICATIONS_EMAIL = var.store_notifications_email
  }
  web_env = {
    APP_ENV              = "staging"
    NEXT_PUBLIC_SITE_URL = local.web_url
    API_BASE_URL         = local.api_url
  }
}

resource "google_cloud_run_v2_service" "api" {
  name                = "store-api"
  location            = var.region
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.api.email

    scaling {
      max_instance_count = 2
    }

    containers {
      image = local.placeholder_service

      resources {
        limits   = { cpu = "1", memory = "512Mi" }
        cpu_idle = true
      }

      dynamic "env" {
        for_each = local.api_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = toset(local.api_secrets)
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.app[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  # The deployment workflow chooses the image.
  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_secret_manager_secret_iam_member.api]
}

resource "google_cloud_run_v2_service" "web" {
  name                = "store-web"
  location            = var.region
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.web.email

    scaling {
      max_instance_count = 2
    }

    containers {
      image = local.placeholder_service

      resources {
        limits   = { cpu = "1", memory = "512Mi" }
        cpu_idle = true
      }

      dynamic "env" {
        for_each = local.web_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = toset(local.web_secrets)
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.app[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_secret_manager_secret_iam_member.web]
}

resource "google_cloud_run_v2_job" "migrate" {
  name                = "store-migrate"
  location            = var.region
  deletion_protection = false

  template {
    template {
      service_account = google_service_account.api.email
      max_retries     = 0

      containers {
        image   = local.placeholder_job
        command = ["alembic"]
        args    = ["upgrade", "head"]

        env {
          name = "DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.app["DATABASE_URL"].secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image, client, client_version]
  }

  depends_on = [google_secret_manager_secret_iam_member.api]
}

# Both addresses are reachable from the internet. The web asks for a password, and every
# route of the API asks for its own credential.
resource "google_cloud_run_v2_service_iam_member" "public" {
  for_each = {
    api = google_cloud_run_v2_service.api.name
    web = google_cloud_run_v2_service.web.name
  }
  location = var.region
  name     = each.value
  role     = "roles/run.invoker"
  member   = "allUsers"
}
