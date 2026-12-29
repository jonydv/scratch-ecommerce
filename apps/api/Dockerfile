FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.14-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --compile-bytecode

FROM python:3.14-slim
WORKDIR /srv
RUN useradd --system --no-create-home app
# Nothing installs packages at run time, and pip carries its own copies of old libraries.
RUN python -m pip uninstall --yes pip
# Uploaded photos. A volume keeps them in local development.
RUN mkdir media && chown app media
COPY --from=build /srv/.venv ./.venv
COPY app ./app
COPY scripts ./scripts
COPY alembic.ini ./
COPY migrations ./migrations
USER app
ENV PATH="/srv/.venv/bin:$PATH" PORT=8080
# Cloud Run sets PORT.
CMD ["sh", "-c", "exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port $PORT"]
