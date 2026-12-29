# 0004. Local task queue

- Status: accepted
- Date: 2026-12-29

## Context

Background tasks run on Cloud Tasks in the cloud. Local development must not require a Google Cloud project.

## Decision

Tasks go through one interface with two implementations: Cloud Tasks in deployed environments, and an in-process one for local development and tests.

## Consequences

The Cloud Tasks implementation has to be verified in the test environment, because local runs do not exercise it.
