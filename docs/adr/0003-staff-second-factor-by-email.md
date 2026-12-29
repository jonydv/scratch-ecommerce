# 0003. Staff second factor by email code

- Status: accepted
- Date: 2026-12-29

## Context

Staff sign-in requires a second factor. The plan did not say which one.

## Decision

A single-use numeric code sent by email. Proposed values: valid for 10 minutes, at most 5 attempts, stored hashed.

## Consequences

It is simple to use and needs no extra app. It is weaker than an authenticator app: whoever controls the mailbox can reset the password and receive the code. Staff mailboxes must therefore have their own second factor. Sign-in also depends on the email provider being available.
