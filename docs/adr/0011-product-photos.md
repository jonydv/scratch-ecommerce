# 0011. Product photos

- Status: accepted
- Date: 2026-12-29

## Context

The plan keeps photos in Cloudflare R2. Enabling R2 needs a payment method, and there is none yet.

## Decision

- The API keeps photos behind a small storage interface. For now its only implementation is a folder (`MEDIA_DIR`), a Docker volume with `docker compose`.
- Each upload is re-encoded to WebP, at most 1600 px per side, which also drops location and camera data.
- The web app serves them at `/media/...`, because the browser talks only to Next.js.
- Photos are not required to publish: a placeholder stands in for them. The plan asked for three; this was changed after the first real use of the backoffice.
- Outside local development, uploading fails: the disk of a container is lost on every restart.

## Consequences

- Before real photos are loaded, or the test environment needs them, R2 has to be added. It needs a new dependency to talk to it.
- Photos uploaded locally do not move to R2 by themselves.
- The limit of server action requests in the web app is 9 MB, for every action, so that a photo fits.
