# CLAUDE.md — Travel Assistant

A FastAPI web app where travellers save trips and a language model streams a day-by-day itinerary for each one. Group coursework for Web Systems (USJ, 2026–2027), graded against `Final_Project_Brief.pdf`. It is not a booking tool: no prices, flights or hotels from real APIs.

All three group members must be able to explain every line in the defence. Prefer plain, readable code over clever code. The stack below is a starting point: propose another library when it fits better, and record it in ADR-0002.

## Project memory

[`docs/README.md`](docs/README.md) is the index. Read only what the task needs. The design (pages, tables, routes, where the model is called) lives in the [`README.md`](README.md) because the brief requires it there; keep it in sync with the code. Before ending a piece of work, update `docs/roadmap.md` (Now), `CHANGELOG.md` (Unreleased) and add an ADR for any new hard-to-reverse decision.

## Commands

```bash
uv sync                                   # install
uv run pytest                             # must pass before saying "done"
uv run ruff check . && uv run ruff format --check .   # must pass before saying "done"
uv run alembic upgrade head               # apply migrations
uv run alembic revision --autogenerate -m "add x"     # new migration after changing models
uv run uvicorn app.main:app --reload      # run at http://localhost:8000
```

## Stack

- Python 3.12, uv, FastAPI, Pydantic v2, pydantic-settings ([ADR-0002](docs/adr/0002-stack.md))
- SQLAlchemy 2.0 ORM + Alembic; SQLite locally, Neon Postgres (psycopg 3) deployed ([ADR-0002](docs/adr/0002-stack.md))
- Plain HTML/CSS/JS in `static/`, served by FastAPI ([ADR-0003](docs/adr/0003-vanilla-frontend-served-by-fastapi.md))
- Argon2 password hashing (pwdlib), PyJWT in an `HttpOnly` cookie ([ADR-0004](docs/adr/0004-jwt-in-httponly-cookie.md))
- Gemma 4 E4B on llama.cpp's `llama-server` on our server in production, fake streaming model for tests and offline dev ([ADR-0010](docs/adr/0010-gemma-on-llama-server.md)). The fake model works; the llama-server client isn't built yet: see `docs/roadmap.md`
- SSE streaming, itinerary saved only on completion ([ADR-0006](docs/adr/0006-sse-streaming-save-on-completion.md))
- Hosted on our own server behind Caddy, deployed by GitHub Actions over SSH ([ADR-0009](docs/adr/0009-own-server-behind-caddy.md)); pytest + GitHub Actions for CI ([PRD-0004](docs/prd/0004-tests-and-ci.md))

## Architecture

```
app/
  main.py          # app factory, routers, static mount, error handlers
  config.py        # Settings from env vars (pydantic-settings)
  db.py            # engine, session dependency
  models.py        # SQLAlchemy tables: User, Trip, Itinerary
  schemas.py       # Pydantic request/response models
  security.py      # hashing, JWT, get_current_user dependency
  errors.py        # error format and exception handlers
  routers/         # auth.py, trips.py, itineraries.py
  llm/             # base.py (interface), fake.py, prompts.py, slots.py; llama.py not built yet
static/            # *.html, css/, js/
alembic/           # migrations
tests/             # pytest, uses SQLite and the fake model
scripts/           # not built yet: one-off tools, e.g. measure_latency.py for the report
deploy/            # systemd unit, Caddy site and deploy script for the server
```

- Routers never query another user's rows: every trip lookup filters by `user_id = current_user.id` and returns `404` when nothing matches.
- Routers talk to the model only through the `llm` interface, never to llama-server directly.
- The front-end only talks to the back-end through `/api/*`; no server-rendered data in the HTML.
- Schema changes go through an Alembic migration, never `create_all()` against Neon.

## Don'ts

- Don't build SQL from strings; use the ORM or bound parameters.
- Don't commit `.env`, keys, or real database URLs. New settings go in `config.py`, `.env.example` and the README table.
- Don't put model output into the page with `innerHTML`; use `textContent`.
- Don't call the real model (llama-server) from tests.
- Don't save an itinerary row before the stream finishes.
- Don't add an admin role or any route that reads other users' data ([ADR-0008](docs/adr/0008-single-user-role.md)).
- Don't add a front-end framework, build step or Streamlit/Gradio.
