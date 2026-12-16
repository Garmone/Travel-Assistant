# PRD-0004: Tests and continuous integration (extension E3)

- **Status:** Accepted
- **Date:** 2026-12-09

## Problem

Three people push to the same repository in a short time. Without automated checks, a change to one router can break login or ownership rules without anyone noticing until the live demo.

## Users

The three group members, on every push; the lecturer, who checks the extension works.

## Goals

- `uv run pytest` covers the brief's core rules: accounts, ownership, validation, streaming and model failure.
- GitHub Actions runs lint and tests on every push and pull request, and the badge or run history shows them passing.

## Non-goals

- Browser or end-to-end tests of the HTML pages.
- Tests against the real model (llama-server) or Neon.
- Coverage targets.

## Requirements

- **Test setup:** FastAPI `TestClient`, a fresh SQLite database per test (or per session with rollback), `LLM_PROVIDER=fake`. A second fake that raises lets tests cover the failure path.
- **Tests to have, at least:**
  - register, duplicate email (`409`), login, wrong password (`401`), logout, `/me` without cookie (`401`);
  - password stored as an Argon2 hash;
  - trips CRUD and validation (`422` on bad dates, over 14 days);
  - user B gets `404` on user A's trip and itineraries, for every method;
  - generation streams `token` events then `done`, and saves one row;
  - generation with a failing model sends an `error` event and saves nothing;
  - errors use the shared `{"error": {"code", "message"}}` shape.
- **Workflow:** `.github/workflows/ci.yml`, on `push` and `pull_request`: checkout, install uv (`astral-sh/setup-uv`), `uv sync --frozen`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest`. No secrets needed.

## Acceptance criteria

- [x] `uv run pytest` passes locally with no network access.
- [x] A push to `main` triggers the workflow and it goes green.
- [ ] Breaking an ownership check on purpose makes CI fail.
- [ ] The report explains what is tested and shows a passing run.

## Open questions

- None.
