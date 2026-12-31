variable "project_id" {
  description = "Id of the test project in Google Cloud."
  type        = string
}

variable "region" {
  description = "São Paulo, next to the Neon database."
  type        = string
  default     = "southamerica-east1"
}

variable "github_repository" {
  description = "owner/name of the repository allowed to deploy."
  type        = string
}

variable "google_client_id" {
  description = "OAuth client for Google sign-in. Not a secret. Empty hides the button."
  type        = string
  default     = ""
}

variable "email_from" {
  description = "Sender address. Without an own domain, Resend only delivers to the account owner."
  type        = string
  default     = "onboarding@resend.dev"
}

variable "talo_user_id" {
  description = "User of the Talo sandbox. Not a secret. Empty: the store takes no orders."
  type        = string
  default     = ""
}

variable "store_notifications_email" {
  description = "Where the store is told about a new arrepentimiento. Empty sends nothing."
  type        = string
  default     = ""
}
