# Terraform creates the empty secrets. A person adds the values with
# infra/set-secrets.ps1, so they never reach the Terraform state or the repository.

locals {
  api_secrets = [
    "DATABASE_URL",
    "GOOGLE_CLIENT_SECRET",
    "INTERNAL_API_TOKEN",
    "RESEND_API_KEY",
    "SESSION_SECRET",
    "TALO_CLIENT_ID",
    "TALO_CLIENT_SECRET",
  ]
  web_secrets = ["INTERNAL_API_TOKEN", "SITE_ACCESS_PASSWORD"]
}

resource "google_secret_manager_secret" "app" {
  for_each  = toset(concat(local.api_secrets, local.web_secrets))
  secret_id = each.value

  replication {
    auto {}
  }

  depends_on = [google_project_service.enabled]
}

resource "google_secret_manager_secret_iam_member" "api" {
  for_each  = toset(local.api_secrets)
  secret_id = google_secret_manager_secret.app[each.value].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.api.member
}

resource "google_secret_manager_secret_iam_member" "web" {
  for_each  = toset(local.web_secrets)
  secret_id = google_secret_manager_secret.app[each.value].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.web.member
}
