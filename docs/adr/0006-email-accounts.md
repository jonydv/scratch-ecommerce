# 0006. Email accounts

- Status: accepted
- Date: 2026-12-29

## Context

Registration, verification, sign-in and recovery, as described in `docs/plan/07-auth-and-permissions.md`.

## Decision

- **Sessions** are random tokens. Only their digest is stored. The web app keeps the token in an `HttpOnly`, `SameSite=Lax` cookie, `Secure` outside local development.
- **Email links** carry the id of a single-use record, signed with `SESSION_SECRET`. The token is never stored or queued, and events carry only ids.
- **No account disclosure:** registration, resend and recovery answer the same whether the address has an account. Registering an existing address sends it a "you already have an account" email.
- **Unverified accounts:** a new registration replaces the password and name, and cancels older links.
- **Limits:** 3 emails per address per hour. After 5 failed sign-ins the wait starts at 30 seconds and doubles, up to 15 minutes.
- **Confirming needs a click**, so mail scanners that open links do not use them up.
- **Password reset** also verifies the email, closes every session and signs the person in.
- **Breached passwords** are checked against Pwned Passwords. Only 5 characters of the hash are sent. If the service is down, the password is accepted.
- **Email** goes through Resend's API when `RESEND_API_KEY` is set, with one idempotency key per event and email. Without it, SMTP reaches the local Mailpit.
- `SESSION_SECRET` is read by the API only. The web app does not need it.

## Consequences

- With the local queue, a restart loses pending tasks, and a failed event stays unprocessed. `python -m scripts.retry_events` processes what was left; deployed environments need the Cloud Tasks implementation and that command on a schedule.
- There is no limit per IP address yet. It belongs at Cloudflare and has to be in place before opening.
- Saved addresses are still to be built: they need the localities of the shipping stage. Email change and closure are in ADR 0008.
