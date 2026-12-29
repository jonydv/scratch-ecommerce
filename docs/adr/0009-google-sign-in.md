# 0009. Google sign-in

- Status: accepted, **not yet verified against Google**
- Date: 2026-12-29

## Context

The flow of `docs/plan/07-auth-and-permissions.md`. There is no Google project yet.

## Decision

- The API builds the authorization address, exchanges the code and verifies the ID token (PyJWT). The web app keeps `state`, `nonce` and the PKCE verifier in a 10-minute `HttpOnly` cookie and compares the state.
- The account is found by `sub`. A verified account with a password is linked only after giving that password.
- An unverified account with the same address is taken over by Google, and its password is removed: nobody had proven they owned it.
- Without `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` the button is hidden.
- Google sign-in never opens a staff session.

## Before turning it on

1. Create the OAuth client in Google Cloud, with the redirect address `<SITE_URL>/ingresar/google/callback`.
2. Sign in with a real account: new, returning and linking. The tests sign their own tokens and do not reach Google.
3. Review the button against Google's branding rules.
