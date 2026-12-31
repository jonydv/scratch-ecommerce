# Tienda del Corredor (provisional name)

Online store for the Comechingones corridor, San Luis, Argentina.

- The plan, in Spanish: [`docs/plan/`](docs/plan/README.md)
- Decisions taken after it: [`docs/adr/`](docs/adr/)
- Rules for developers and AI agents: [`AGENTS.md`](AGENTS.md)

## Requirements

Docker, [uv](https://docs.astral.sh/uv/), Node 24 and pnpm 10.

## First run

```sh
cp .env.example .env       # then fill in the values
uvx pre-commit install     # checks secrets and Python code before each commit
docker compose up -d       # PostgreSQL and the local mailbox
```

For local development use `APP_ENV=local` and `NEXT_PUBLIC_SITE_URL=http://localhost:3000`.
Generate `INTERNAL_API_TOKEN` and `SESSION_SECRET` with
`python -c "import secrets; print(secrets.token_hex(32))"`, one value each. The rest of the local values:

```sh
API_BASE_URL=http://localhost:8100
DATABASE_URL=postgresql://store:local-only@localhost:5440/store
SITE_URL=http://localhost:3000
SMTP_HOST=localhost
SMTP_PORT=1025
EMAIL_FROM=tienda@example.com
```

The commands below chain with `&&`. In Windows PowerShell 5.1, run each part on its own line.

## Run

| What | Command | Address |
| --- | --- | --- |
| Database schema | `cd apps/api && uv run --env-file ../../.env alembic upgrade head` | |
| API | `cd apps/api && uv run uvicorn app.main:create_app --factory --reload --port 8100` | http://localhost:8100/docs |
| Web | `cd apps/web && pnpm install && pnpm dev` | http://localhost:3000 |
| Mailbox | `docker compose up -d` | http://localhost:8025 |
| Both apps as production images | `docker compose --profile app up -d --build` | same ports |

PostgreSQL listens on port 5440.

## Backoffice

It is at http://localhost:3000/backoffice. Register an account, confirm its email, and make it the
first administrator. The sign-in code arrives in the local mailbox.

```sh
cd apps/api && uv run --env-file ../../.env python -m scripts.grant_role you@example.com admin
# or, with the apps in Docker:
docker compose --profile app exec api python -m scripts.grant_role you@example.com admin
```

To start with three example products (a T-shirt, a trainer and a mug, with invented prices):

```sh
docker compose --profile app exec api python -m scripts.seed_example_catalog
```

Buying while trying the store uses up its stock. `scripts.restock_example_catalog`, run the same way, puts it back.

## Botón de arrepentimiento

Set `STORE_NOTIFICATIONS_EMAIL` in `.env` to be told by email about each new request; without it they
only show in the backoffice. The refund is made by hand in Talo and then recorded by an administrator.
See [`docs/adr/0019-arrepentimiento-and-returns.md`](docs/adr/0019-arrepentimiento-and-returns.md).

## Test environment

How to create it and publish to it: [`infra/README.md`](infra/README.md).

## Operations

Emails that were not sent, for example because the API restarted, are retried with
`cd apps/api && uv run --env-file ../../.env python -m scripts.retry_events`.

## Check

```sh
cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests scripts && uv run pytest
cd apps/web && pnpm format:check && pnpm lint && pnpm typecheck && pnpm test && pnpm build
```

The web tests need a browser once: `pnpm exec playwright install chromium`. The API tests need Docker.

The account journeys run against the whole stack:

```sh
docker compose --profile app up -d --build
cd apps/web && pnpm test:flows
```

The store journey needs the example products loaded (see Backoffice). The journeys that buy also need
the Talo sandbox: in GitHub, as the four `TALO_` secrets of the repository; without them they are skipped.

## Payments

Transfers go through the [Talo sandbox](https://docs.talo.com.ar/sandbox). Put the four `TALO_` variables of
`.env.example` in `.env`; without them the store takes no orders. A locality needs a delivery fee
(backoffice) before anyone can buy there.

Run these on any change to payments. Both create test payments in the sandbox:

```sh
cd apps/api && TALO_SANDBOX_TESTS=1 uv run pytest tests/test_talo_sandbox.py
cd apps/web && pnpm test:flows   # includes a whole purchase
```

The purchase journey sells one unit of the example trainer each time, so it needs stock.

After changing the API contract, run `pnpm api:types` in `apps/web` and commit the result.

## Design system

Tokens are in [`apps/web/src/styles/tokens.css`](apps/web/src/styles/tokens.css) and components in
`apps/web/src/components/ui`. Run these from `apps/web`.

| What | Command |
| --- | --- |
| Browse the components | `pnpm storybook` (http://localhost:6006) |
| Accessibility of whole pages | `pnpm build && pnpm test:pages` |
| Speed and size budgets | `pnpm build && pnpm test:speed` |
| Visual comparison | `pnpm visual:browser` in one terminal, then `pnpm build-storybook && pnpm test:visual` |

After an intended visual change, update the screenshots with
`pnpm test:visual --update-snapshots=all`, and review the new images in the pull request.

`test:speed` needs Chrome. If it is not installed, set `CHROME_PATH` to the Playwright Chromium.
