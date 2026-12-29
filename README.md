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
Generate `INTERNAL_API_TOKEN` with `python -c "import secrets; print(secrets.token_hex(32))"`.

## Run

| What | Command | Address |
| --- | --- | --- |
| API | `cd apps/api && uv run uvicorn app.main:create_app --factory --reload --port 8100` | http://localhost:8100/docs |
| Web | `cd apps/web && pnpm install && pnpm dev` | http://localhost:3000 |
| Mailbox | `docker compose up -d` | http://localhost:8025 |
| Both apps as production images | `docker compose --profile app up -d --build` | same ports |

PostgreSQL listens on port 5440.

## Check

```sh
cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests && uv run pytest
cd apps/web && pnpm format:check && pnpm lint && pnpm typecheck && pnpm test && pnpm build
```
