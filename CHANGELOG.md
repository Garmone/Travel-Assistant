# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Removed

- The Groq settings (`LLM_PROVIDER=groq`, `GROQ_API_KEY`, `GROQ_MODEL`): the model runs on our server instead.

### Added

- FastAPI app skeleton: settings from env vars, SQLAlchemy + Alembic with the `users` table, one error format for every response, `/api/health`.
- Accounts: register, log in, log out and current user, with Argon2 hashes and a 7-day JWT in an HttpOnly cookie.
- Pages: landing, login, register, trips list and trip page, keyboard accessible.
- Tests for accounts, error format and served pages (pytest, in-memory SQLite).
- Trips: create, list, view, edit and delete your own trips, with dates checked (end after start, at most 14 days) and other users' trips answered with 404.
- Validation errors now carry readable, per-field messages.
- GitHub Actions CI: ruff lint, format check and pytest on every push and pull request.
- Deployment setup for our own server at https://137-74-163-216.sslip.io: Caddy for HTTPS, uvicorn under systemd, Neon Postgres, a setup script, and a deploy job in CI after the tests pass on `main` ([ADR-0009](docs/adr/0009-own-server-behind-caddy.md)). The server is set up and the first deploy went through.
- `setup-server.sh` warns when sshd's `AllowUsers` doesn't list `travel`, which blocks CI deploys.
- `setup-server.sh` also shows a deploy file that isn't installed yet and asks before installing it, as it does for a changed one, since the server's clone is writable by `travel`.
- Itinerary generation with the fake model: `POST /api/trips/{id}/itineraries` streams the plan as Server-Sent Events and saves it only when it finishes; list and delete saved versions; at most two generations at once (`429` otherwise); model failures answer `502`/`503` or end the stream with an `error` event. The trip page streams the text in and lists the saved versions. New `itineraries` table ([PRD-0003](docs/prd/0003-itinerary-generation.md)).
- Itineraries from Gemma 4 E4B on our own server: `LlamaClient` streams from llama-server's chat completions API, with tests against a fake llama-server. `setup-server.sh` adds a 2 GB swap file, downloads llama.cpp b13378 and the model checked against pinned sha256 sums, and installs `llama-server.service` with 2 slots of 4096 tokens ([ADR-0010](docs/adr/0010-gemma-on-llama-server.md), [ADR-0012](docs/adr/0012-two-llama-server-slots.md)).
- The live app passes the deploy runbook's verify steps with Gemma on the server (2026-12-18): the brief's test with a new account, streaming through Caddy without buffering (each token arrives on its own, first after about 2 s, 17 s in all), another account gets `404` for the first one's trip, and Neon stores `argon2id` hashes.
- Project docs: README with the design (users, pages, tables, API routes, where the model is called), CLAUDE.md, PRDs 0001–0004, ADRs, streaming design note, deploy runbook and roadmap.

