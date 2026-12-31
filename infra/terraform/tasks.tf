resource "google_cloud_tasks_queue" "events" {
  name     = "events"
  location = var.region

  retry_config {
    max_attempts = 10
    min_backoff  = "10s"
    max_backoff  = "600s"
  }

  depends_on = [google_project_service.enabled]
}

resource "google_cloud_tasks_queue_iam_member" "api_enqueues" {
  name     = google_cloud_tasks_queue.events.name
  location = var.region
  role     = "roles/cloudtasks.enqueuer"
  member   = google_service_account.api.member
}

# Needed to create tasks that are sent with this identity.
resource "google_service_account_iam_member" "api_acts_as_tasks" {
  service_account_id = google_service_account.tasks.name
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.api.member
}

# Once an hour, not more often: every run wakes the free database up.
resource "google_cloud_scheduler_job" "hourly" {
  for_each = {
    "retry-events"      = "retry"
    "order-expirations" = "order-expirations"
    "pending-refunds"   = "pending-refunds"
  }
  name     = each.key
  region   = var.region
  schedule = "0 * * * *"

  http_target {
    http_method = "POST"
    uri         = "${local.api_url}/internal/events/${each.value}"

    oidc_token {
      service_account_email = google_service_account.tasks.email
      audience              = local.api_url
    }
  }

  depends_on = [google_project_service.enabled]
}
