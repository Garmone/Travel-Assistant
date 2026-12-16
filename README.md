# Travel Assistant

[![CI](https://github.com/Garmone/Travel-Assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/Garmone/Travel-Assistant/actions/workflows/ci.yml)

A web app that plans trips. You describe a trip (where, when, budget, what you like) and a language model writes a day-by-day itinerary that appears on screen as it is generated. Trips and every itinerary version are saved to your account, and nobody else can see them.

Final project for Web Systems (34621), Universidad San Jorge, 2026–2027.

- **Live:** https://137-74-163-216.sslip.io (not up yet: the server setup is pending, see the [roadmap](docs/roadmap.md))
- **Team:** Nicolás Garcia, Ricardo Buxton, Sami Ait Aissi

## Run it locally

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env              # then fill in the values
uv run alembic upgrade head       # create the tables
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000 for the app and http://localhost:8000/docs for the API documentation.

With `LLM_PROVIDER=fake` the app needs no model server; once itinerary generation is built, it streams a canned itinerary.

### Settings

All settings come from environment variables (a `.env` file locally, `/etc/travel-assistant.env` on the server).

| Variable | Example | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./dev.db` | SQLite (or the Neon `dev` branch) locally, the Neon `production` branch deployed. Always Neon's direct string, not the pooled one |
| `JWT_SECRET` | long random string | Signs the session token |
| `JWT_EXPIRE_MINUTES` | `10080` | Session length (7 days) |
| `COOKIE_SECURE` | `false` locally, `true` deployed | Send the cookie over HTTPS only |
| `LLM_PROVIDER` | `fake` or `llama` | Which model client to use |
| `LLM_URL` | `http://127.0.0.1:8081` | llama-server's address, when `LLM_PROVIDER=llama` |

`LLM_PROVIDER=llama` and `LLM_URL` come with the model on the server ([ADR-0010](docs/adr/0010-gemma-on-llama-server.md)), which isn't built yet. Until then `app/config.py` accepts only `fake` (and the old `groq`), so keep `LLM_PROVIDER=fake`.

## Design

### Users

There is one kind of user, the traveller. A traveller can:

- register, log in and log out;
- create, view, edit and delete their own trips;
- generate an itinerary for a trip, optionally with extra instructions ("more museums, no early mornings");
- see every itinerary generated for a trip and delete the ones they don't want.

A traveller can never read or change another traveller's trips or itineraries. Requests for someone else's data get `404`, the same as data that doesn't exist. There is no admin role ([ADR-0008](docs/adr/0008-single-user-role.md)).

### Pages

Plain HTML, CSS and JavaScript served by FastAPI from `static/`. Every page works with the keyboard alone.

| Page | What it shows |
|---|---|
| `/` | Landing page with links to log in or register |
| `/register.html` | Registration form |
| `/login.html` | Login form |
| `/trips.html` | The user's trips, and a form to create one |
| `/trip.html?id=N` | One trip: its details (editable) and a delete button. *Planned* ([PRD-0003](docs/prd/0003-itinerary-generation.md)): the *Generate itinerary* button, the streaming output and the list of saved versions |

### Data model

Three tables, each owned through the one above it. `users` and `trips` exist; `itineraries` is *planned* and comes with itinerary generation ([PRD-0003](docs/prd/0003-itinerary-generation.md)).

```mermaid
erDiagram
    users ||--o{ trips : owns
    trips ||--o{ itineraries : has
    users {
        int id PK
        string email UK
        string password_hash
        datetime created_at
    }
    trips {
        int id PK
        int user_id FK
        string title
        string destination
        date start_date
        date end_date
        int travellers
        string budget "budget | mid | luxury"
        string interests
        string notes
        datetime created_at
        datetime updated_at
    }
    itineraries {
        int id PK
        int trip_id FK
        text content
        string instructions
        string model
        int latency_ms
        int input_tokens
        int output_tokens
        datetime created_at
    }
```

- Deleting a user deletes their trips; deleting a trip deletes its itineraries (`ON DELETE CASCADE`).
- `end_date >= start_date`, and a trip lasts at most 14 days so the prompt and answer stay bounded.
- An itinerary row is written only after the model finishes, so a failed generation leaves nothing behind ([ADR-0006](docs/adr/0006-sse-streaming-save-on-completion.md)).
- `latency_ms` and the token counts feed the latency and cost section of the report.

### API

FastAPI under `/api`, documented at `/docs`. Inputs are validated with Pydantic. Every error has the same shape:

```json
{ "error": { "code": "trip_not_found", "message": "Trip not found." } }
```

Validation errors (`422`) add a `fields` list so the pages can show each message next to its input:

```json
{ "error": { "code": "validation_error", "message": "Some fields are not valid.",
             "fields": [{ "field": "password", "message": "Use at least 8 characters." }] } }
```

| Method | Route | Auth | Success | Notes |
|---|---|---|---|---|
| `POST` | `/api/auth/register` | – | `201` | `409` if the email is taken |
| `POST` | `/api/auth/login` | – | `200` | Sets the `HttpOnly` session cookie; `401` on bad credentials |
| `POST` | `/api/auth/logout` | – | `204` | Clears the cookie, even if the session already expired |
| `GET` | `/api/auth/me` | ✓ | `200` | The current user |
| `GET` | `/api/trips` | ✓ | `200` | The user's trips |
| `POST` | `/api/trips` | ✓ | `201` | |
| `GET` | `/api/trips/{trip_id}` | ✓ | `200` | |
| `PATCH` | `/api/trips/{trip_id}` | ✓ | `200` | |
| `DELETE` | `/api/trips/{trip_id}` | ✓ | `204` | Also deletes its itineraries |
| `GET` | `/api/trips/{trip_id}/itineraries` | ✓ | `200` | Newest first. *Planned* ([PRD-0003](docs/prd/0003-itinerary-generation.md)) |
| `POST` | `/api/trips/{trip_id}/itineraries` | ✓ | `200` SSE | **Calls the model.** Streams the itinerary, saves it when done. *Planned* |
| `DELETE` | `/api/trips/{trip_id}/itineraries/{itinerary_id}` | ✓ | `204` | *Planned* |
| `GET` | `/api/health` | – | `200` | Checked by the deploy script |

Status codes used: `200`, `201`, `204`, `401` (not logged in), `404` (missing or not yours), `409` (conflict), `422` (invalid input), `429` (model busy: both generation slots in use), `502`/`503` (model failed or unavailable).

### Where the model is called

Only in `POST /api/trips/{trip_id}/itineraries`. The route loads the trip (checking it belongs to the user), builds a prompt from its fields plus the optional instructions, and streams the model's answer to the browser as Server-Sent Events. The model client is chosen by `LLM_PROVIDER`: in production, Gemma 4 E4B served by llama.cpp's `llama-server` on the same machine; in tests and offline development, a fake streaming model ([ADR-0010](docs/adr/0010-gemma-on-llama-server.md)). Event format and failure handling are in [docs/design/itinerary-streaming.md](docs/design/itinerary-streaming.md).

### Architecture

```mermaid
flowchart LR
    B[Browser<br/>HTML, CSS, JS] -- "fetch /api/*<br/>session cookie" --> A[FastAPI on our server<br/>behind Caddy]
    A -- "static pages" --> B
    A -- "SSE tokens" --> B
    A -- "SQLAlchemy" --> D[(Neon Postgres)]
    A -- "streaming chat completion<br/>127.0.0.1:8081" --> G[llama-server<br/>Gemma 4 E4B, same server]
```

## Course requirements

| # | Requirement | Where |
|---|---|---|
| C1 | Own front-end, keyboard usable | `static/`, [ADR-0003](docs/adr/0003-vanilla-frontend-served-by-fastapi.md) |
| C2 | FastAPI, validation, status codes, one error format, `/docs` | `app/`, API table above |
| C3 | Register, log in, log out, hashed passwords | [PRD-0001](docs/prd/0001-accounts.md), [ADR-0004](docs/adr/0004-jwt-in-httponly-cookie.md) |
| C4 | Three related tables, per-user ownership | Data model above (`itineraries` planned), [PRD-0002](docs/prd/0002-trips.md) |
| C5 | Streaming AI feature with clean failures | [PRD-0003](docs/prd/0003-itinerary-generation.md), [design](docs/design/itinerary-streaming.md) |
| C6 | Secrets only in environment variables | Settings above |
| C7 | Public HTTPS URL, managed database | [Deploy runbook](docs/runbooks/deploy.md) |
| E3 | Tests and CI on every push | [PRD-0004](docs/prd/0004-tests-and-ci.md) |

## Project docs

[docs/README.md](docs/README.md) indexes the PRDs, ADRs, design notes, runbooks and roadmap.
