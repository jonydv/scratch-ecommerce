# 0010. Test environment

- Status: accepted, **not yet deployed**
- Date: 2026-12-29

## Context

Stage 1 closes when the account journeys work in a test environment (`docs/plan/01-overview.md`).

## Decision

- **Cloud Run** in `southamerica-east1` for the web and the API, and the Neon database in the same area.
- **Cloud Tasks** runs background work. Each task calls the API back with a Google identity token of a service account, so no secret is stored in it. Cloud Scheduler retries pending events once an hour: more often would keep the free database awake.
- **The API has a public address.** Every route asks for the internal credential or, for tasks, the Google token. Closing it with Cloud Run IAM would add a second token to every call of the web app.
- **The site asks for one shared password** (`SITE_ACCESS_PASSWORD`) and tells search engines not to index it.
- **Terraform** creates the resources, with its state in a bucket of the project. Secret values are added by a person and never reach the state.
- **GitHub Actions** publishes what reaches `main`, signing in with workload identity: no key is stored.
- Migrations run as a Cloud Run job before the new version is published.

## Consequences

- Until there is a domain, emails only reach the owner of the Resend account.
- Production will need its own project, a manual approval and gradual traffic.
- The Playwright journeys do not run against this environment yet: they read a local mailbox.
