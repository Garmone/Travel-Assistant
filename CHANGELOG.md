# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- FastAPI app skeleton: settings from env vars, SQLAlchemy + Alembic with the `users` table, one error format for every response, `/api/health`.
- Accounts: register, log in, log out and current user, with Argon2 hashes and a 7-day JWT in an HttpOnly cookie.
- Pages: landing, login, register and an empty trips page, keyboard accessible.
- Tests for accounts, error format and served pages (pytest, in-memory SQLite).
- GitHub Actions CI: ruff lint, format check and pytest on every push and pull request.
- Project docs: README with the design (users, pages, tables, API routes, where the model is called), CLAUDE.md, PRDs 0001–0004, ADRs 0001–0008, streaming design note, deploy runbook and roadmap.
