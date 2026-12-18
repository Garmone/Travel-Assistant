# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- FastAPI app skeleton: settings from env vars, SQLAlchemy + Alembic with the `users` table, one error format for every response, `/api/health`.
- Accounts: register, log in, log out and current user, with Argon2 hashes and a 7-day JWT in an HttpOnly cookie.
- Pages: landing, login, register, trips list and trip page, keyboard accessible.
- Tests for accounts, error format and served pages (pytest, in-memory SQLite).
- Trips: create, list, view, edit and delete your own trips, with dates checked (end after start, at most 14 days) and other users' trips answered with 404.
- Validation errors now carry readable, per-field messages.
- GitHub Actions CI: ruff lint, format check and pytest on every push and pull request.
- Deployment setup for our own server at https://137-74-163-216.sslip.io: Caddy for HTTPS, uvicorn under systemd, Neon Postgres, a setup script, and a Deploy workflow that tests and deploys `main` only when started by hand ([ADR-0009](docs/adr/0009-own-server-behind-caddy.md), [ADR-0011](docs/adr/0011-manual-deploys.md)). The server is set up and the first deploy went through.
- `setup-server.sh` warns when sshd's `AllowUsers` doesn't list `travel`, which blocks CI deploys.
- Project docs: README with the design (users, pages, tables, API routes, where the model is called), CLAUDE.md, PRDs 0001–0004, ADRs 0001–0011, streaming design note, deploy runbook and roadmap.

