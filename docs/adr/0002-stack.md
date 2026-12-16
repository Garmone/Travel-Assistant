# ADR-0002: Stack

- **Status:** Accepted. Hosting superseded by [ADR-0009](0009-own-server-behind-caddy.md); the model provider (`groq`) by [ADR-0010](0010-gemma-on-llama-server.md)
- **Date:** 2026-12-09

## Context

The brief fixes some choices: FastAPI for the API, a relational database with a managed instance when deployed, free tools only, Python 3.12+. We have no P2/P3 code worth reusing, so the rest is open. Everything must deploy to a free plan and be explainable by all three members.

## Decision

- **Python 3.12, managed with uv**, linted and formatted with ruff.
- **FastAPI + Pydantic v2**, settings read from environment variables with pydantic-settings.
- **SQLAlchemy 2.0 ORM** for all database access, **Alembic** for migrations.
- **SQLite** locally and in tests; **PostgreSQL on Neon** (free plan) deployed, through psycopg 3. Same code, different `DATABASE_URL`.
- **Render** free web service for hosting.
- Libraries: `fastapi[standard]`, `pydantic-settings`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `pwdlib[argon2]`, `pyjwt`, `groq`; dev: `pytest`, `ruff`.

## Alternatives considered

- **Raw SQL with `sqlite3`/psycopg:** less to learn, but every query has to be parameterised by hand (a graded security point), and SQLite and Postgres dialects differ.
- **SQLModel:** less boilerplate, but thinner documentation and it ties table classes to API schemas; separate Pydantic schemas are easier to explain.
- **`create_all()` instead of Alembic:** zero setup, but any schema change after data exists on Neon means dropping tables by hand.
- **Railway, Fly.io, Vercel:** Railway and Fly ask for a card; Vercel's serverless functions cut long streaming responses. Render is the course's tool.

## Consequences

- Queries are parameterised by construction, and the same models run on SQLite and Postgres.
- Neon gives `postgresql://` URLs; `config.py` must rewrite them to `postgresql+psycopg://` for SQLAlchemy.
- The library list is a starting point. Swapping or adding a library when we need something else is fine without a new ADR (update this list and `CLAUDE.md`); replacing a core piece (framework, database, ORM, host) gets a new ADR.
- Render's free plan sleeps after 15 minutes idle and has no pre-deploy step, so migrations run in the start command and the app must be woken before the defence.
