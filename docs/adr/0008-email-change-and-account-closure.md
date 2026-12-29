# 0008. Email change and account closure

- Status: accepted
- Date: 2026-12-29

## Context

The last account flows of `docs/plan/07-auth-and-permissions.md`.

## Decision

- Both ask for the password again.
- **Email change:** the link goes to the new address and lasts 24 hours. The current address is told when the change is requested. Confirming closes every session and cancels pending recovery links. A password change or reset cancels a pending email change.
- An address that belongs to another account gets the same answer, and its owner gets the "you already have an account" email.
- **Closure** deletes the account, profile, sessions and links. The audit log and the email log keep identifiers only, with no personal data.
- An account with staff roles cannot be closed until another administrator removes them.

## Consequences

- When orders exist, they have to keep their own copy of what the law requires, and closure has to be reviewed with the accountant.
- A Google account has no password: it has to add one with the recovery flow before using these two.
