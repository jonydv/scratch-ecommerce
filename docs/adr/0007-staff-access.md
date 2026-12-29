# 0007. Staff access and roles

- Status: accepted
- Date: 2026-12-29

## Context

Roles and the staff sign-in of `docs/plan/07-auth-and-permissions.md`, with the emailed code of ADR 0003.

## Decision

- Staff sessions are a **separate kind**, with their own cookie, and last 12 hours. A customer session never reaches the backoffice.
- The **code is derived** from the sign-in id with `SESSION_SECRET`, instead of being random and stored hashed as ADR 0003 says. Nothing about it is stored or queued. It keeps the 10 minutes and 5 attempts, with 5 codes per address per hour.
- Someone without a role gets the same answer as for a wrong password.
- **Permissions** are a fixed map from roles, in `app/core/permissions.py`. Services check them. Every role opens the backoffice; only `admin` manages users and reads the audit log. Each module adds its own permissions when it is built.
- Roles are read on every request, so removing one takes effect at once.
- An administrator cannot remove their own `admin` role, so there is always one.
- The first administrator is made with `python -m scripts.grant_role`, by someone with access to the server. It is audited as `system`.

## Consequences

- Whoever holds `SESSION_SECRET` could compute codes, but still needs the password to start a sign-in.
- The audit log shows identifiers and stored action names, without personal data.
