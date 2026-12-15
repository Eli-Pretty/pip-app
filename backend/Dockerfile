# Production image for the Pip API.
#
# Built and run by Render (and reusable on any Docker host, including AWS
# later). Uses uv for fast, locked installs. psycopg[binary] bundles libpq,
# so no system Postgres libraries are needed.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# uv settings: compile to bytecode for faster startup, and copy packages
# into the image rather than symlinking into the build cache.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

# Install dependencies first, in their own layer, so they are only
# reinstalled when the lockfile changes (not on every code edit).
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# Now the application code.
COPY . .
RUN uv sync --frozen --no-dev

# Put the virtualenv's binaries on PATH so "alembic" and "uvicorn" resolve.
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

# Render injects $PORT. On every start, bring the database schema up to date,
# then serve. Running migrations here (rather than a pre-deploy step) is the
# pragmatic choice on Render's free plan, which runs pre-deploy commands only
# on paid services; "alembic upgrade head" is idempotent and safe for a single
# instance. When this moves to a paid plan or AWS, migrations should move to a
# release/pre-deploy step so multiple instances never race.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
