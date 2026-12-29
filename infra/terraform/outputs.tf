# The first five are copied into GitHub as repository variables. None is a secret.

output "github_variables" {
  value = {
    GCP_PROJECT_ID = var.project_id
    GCP_REGION     = var.region
    GCP_WIF        = google_iam_workload_identity_pool_provider.github.name
    GCP_DEPLOYER   = google_service_account.deployer.email
    WEB_URL        = local.web_url
  }
}

output "google_redirect_uri" {
  description = "Add it to the OAuth client."
  value       = "${local.web_url}/ingresar/google/callback"
}

output "api_url" {
  value = local.api_url
}
