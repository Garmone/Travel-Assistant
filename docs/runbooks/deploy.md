# Runbook: deploy to Render with Neon

## When to use it

- First-time setup of the public URL (milestone M2).
- Checking or fixing a deploy. Routine deploys happen on their own when `main` is pushed.
- Before the defence, to wake the app and run the brief's test.

None of these services should ask for a card. If one does, stop and ask the lecturer.

## First-time setup

1. **Neon:** create a free project (region in the EU, e.g. Frankfurt). Copy the **direct** (not pooled) connection string. It looks like `postgresql://user:pass@host/db?sslmode=require`; `config.py` rewrites the scheme to `postgresql+psycopg://`.
2. **Groq:** create a free API key at console.groq.com.
3. **JWT secret:** generate one locally with `uv run python -c "import secrets; print(secrets.token_urlsafe(48))"`.
4. **Render:** *New → Web Service*, connect the GitHub repository, branch `main`, runtime Python, free instance type.
   - Build command: `pip install uv && uv sync --frozen --no-dev`
   - Start command: `.venv/bin/alembic upgrade head && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/api/health`
   - Environment variables: `PYTHON_VERSION=3.12.8`, `DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES=10080`, `COOKIE_SECURE=true`, `LLM_PROVIDER=groq`, `GROQ_API_KEY`, `GROQ_MODEL`.
5. Create the service and watch the deploy log until it says the app is live.
6. Put the URL in the README.

## Routine deploy

1. Make sure CI is green on your branch or commit.
2. Push to `main`. Render builds and deploys automatically; migrations run at start.
3. Watch the deploy in the Render dashboard (*Events* and *Logs*).

## Verify

1. Open `https://<app>.onrender.com/api/health` and expect `200`. The first request after 15 idle minutes takes up to a minute.
2. Open `/docs` and check the routes are there.
3. Run the brief's test in a private window: register a new account, create a trip, generate an itinerary and watch it stream, log out, log back in, and find the trip and itinerary.
4. Log in as a second new account and check the first account's trip URL gives "Trip not found."
5. In Neon's SQL editor, `SELECT email, password_hash FROM users ORDER BY id DESC LIMIT 2;` shows Argon2 hashes.

## Roll back

- **Code:** in Render, *Events* → pick the last good deploy → *Rollback*. Then revert the bad commit on `main` so the next push doesn't redeploy it.
- **Migration:** a rollback doesn't undo a migration. If the bad deploy changed the schema, run `uv run alembic downgrade -1` locally with `DATABASE_URL` set to the Neon string, then roll back the code. Only downgrade migrations that don't drop data.

## Before the defence

- 5 minutes before presenting, open the URL and log in once so the instance is awake.
- Have a test account ready with one trip and one saved itinerary, in case Groq rate-limits during the demo.

## Gotchas

- Neon suspends idle compute, so the first query can fail on a stale connection: the engine uses `pool_pre_ping=True`.
- The pooled Neon string (with `-pooler` in the host) runs PgBouncer in transaction mode, which conflicts with psycopg's prepared statements. Use the direct string.
- Render's free plan has no pre-deploy command, which is why migrations run in the start command.
