# Test environment

Cloud Run for the web and the API, Cloud Tasks for background work, Secret Manager for the
secrets, and the Neon database. The reasons are in `docs/adr/0010-test-environment.md`.

A person runs these steps once. They need a Google Cloud project with a billing account and a
spending alert, `gcloud` and Terraform 1.17. The commands are for PowerShell, from the
repository root. Replace `PROJECT` with the id of the project.

## 1. Sign in

```powershell
gcloud auth login
gcloud auth application-default login
gcloud config set project PROJECT
gcloud services enable serviceusage.googleapis.com cloudresourcemanager.googleapis.com
```

## 2. A bucket for the Terraform state

```powershell
gcloud storage buckets create gs://PROJECT-terraform --location=southamerica-east1 --uniform-bucket-level-access
```

## 3. Create the resources

Copy `infra/terraform/terraform.tfvars.example` to `terraform.tfvars` and fill it in.
The secrets are created first, because the services need them to have a value.
`set-secrets.ps1` reads them from `.env`, including the two keys of Talo's sandbox.

```powershell
terraform -chdir=infra/terraform init -backend-config="bucket=PROJECT-terraform"
terraform -chdir=infra/terraform apply -target=google_secret_manager_secret.app
.\infra\set-secrets.ps1 -Project PROJECT
terraform -chdir=infra/terraform apply
```

Read what `apply` is going to create before answering `yes`.

## 4. Connect GitHub and Google

1. `terraform -chdir=infra/terraform output` shows the values. None is a secret.
2. In GitHub, **Settings → Secrets and variables → Actions → Variables**, create the five of
   `github_variables`.
3. In the OAuth client, add the address of `google_redirect_uri`.
4. Run the **Deploy to test** workflow, or merge into `main`.

The site asks for a user and a password: any user, and the password given to `set-secrets.ps1`.

## Limits of this environment

- Every hour the scheduler retries pending events, cancels unpaid orders and asks Talo about
  pending refunds. That is three jobs, the number Cloud Scheduler gives free per billing
  account.
- Without an own domain, Resend only delivers to the email of the Resend account.
- The first visit after a while is slow: the containers and the database sleep.
- The first administrator needs access to the database. From the repository root:

```powershell
# The value of DATABASE_URL_NEON in .env, only for this window. It wins over the file.
$env:DATABASE_URL = (Get-Content .env | Where-Object { $_ -match '^DATABASE_URL_NEON=' }) -replace '^DATABASE_URL_NEON=', '' -replace '^["'']|["'']$', ''
cd apps/api
uv run --env-file ../../.env python -m scripts.grant_role you@example.com admin
Remove-Item Env:DATABASE_URL
```
