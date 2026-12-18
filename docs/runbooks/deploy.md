# Runbook: deploy to our server with Neon

The app runs on 137.74.163.216 at **https://137-74-163-216.sslip.io** ([ADR-0009](../adr/0009-own-server-behind-caddy.md)). Caddy handles HTTPS and proxies to uvicorn on `127.0.0.1:8000`. systemd keeps uvicorn running, and the database is on Neon. The model, Gemma 4 E4B, runs under `llama-server` on `127.0.0.1:8081`, also under systemd ([ADR-0010](../adr/0010-gemma-on-llama-server.md)). The files used on the server are in [`deploy/`](../../deploy/).

| What | Where on the server |
|---|---|
| Code (a clone of `main`) | `/srv/travel-assistant`, owned by user `travel` |
| Settings and secrets | `/etc/travel-assistant.env` (`root:travel`, mode `640`) |
| systemd unit | `/etc/systemd/system/travel-assistant.service`, copied from `deploy/` |
| Model service | `/etc/systemd/system/llama-server.service`, copied from `deploy/` |
| llama.cpp b13378 and the model | `/opt/llama.cpp/llama-b13378/`, `/opt/models/gemma-4-E4B_q4_0-it.gguf` (root-owned, checked against the sums in `setup-server.sh`) |
| Swap file (2 GB) | `/swapfile`, listed in `/etc/fstab` |
| Caddy site | `/etc/caddy/travel-assistant.caddy`, copied from `deploy/Caddyfile` and imported from `/etc/caddy/Caddyfile` |
| Restart permission for `travel` | `/etc/sudoers.d/travel-assistant` |

## When to use it

- First-time setup of the server.
- Checking or fixing a deploy. Routine deploys happen on their own when `main` is pushed and CI passes.
- Before the defence, to run the brief's test.

## First-time setup

The root steps are in [`deploy/setup-server.sh`](../../deploy/setup-server.sh). It skips what's already done, so it's safe to run again.

1. **Neon:** the project already exists (free plan, `eu-central-1`) with two branches: `production` for the deployed app and `dev` for local development. Copy the `production` branch's **direct** (not pooled) connection string. It looks like `postgresql://user:pass@host/db?sslmode=require`; `config.py` rewrites the scheme to `postgresql+psycopg://`.
2. **Model:** nothing to create. There is no account or API key ([ADR-0010](../adr/0010-gemma-on-llama-server.md)).
3. **Deploy key** (on a laptop with `gh` logged in): create a key pair for GitHub Actions and store the private half and the server's host key as repository secrets. Keep the `.pub` for the next step, then delete both files.
   ```bash
   ssh-keygen -t ed25519 -N "" -C github-actions-deploy -f deploy_ed25519
   gh secret set DEPLOY_SSH_KEY < deploy_ed25519
   ssh ngarmo@137.74.163.216 'echo "137.74.163.216 $(cut -d" " -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)"' | gh secret set DEPLOY_KNOWN_HOSTS
   ```
4. **Server** (`main` must already contain `deploy/`): copy the script up and run it with sudo. It asks for the Neon string, so it never leaves your terminal.
   ```bash
   scp deploy/setup-server.sh ngarmo@137.74.163.216:
   ssh -t ngarmo@137.74.163.216 "sudo bash setup-server.sh '$(cat deploy_ed25519.pub)'"
   ```
   It creates the `travel` user, clones the repo into `/srv/travel-assistant` and installs uv and the dependencies. It then writes `/etc/travel-assistant.env` (with a fresh `JWT_SECRET`), installs and starts the systemd unit, and adds the sudoers rule and the deploy key. It adds the swap file, downloads llama.cpp and the model (about 5 GB, checked against pinned sha256 sums), installs `llama-server.service` and waits up to 2 minutes for the model to load, then prints its memory and `free -h`. Finally it copies `deploy/Caddyfile` to `/etc/caddy/travel-assistant.caddy` and imports it, restarts Caddy, opens 443 in ufw if ufw is active, and checks `/api/health`.
5. Push to `main` (or re-run the latest CI run) to check the key works.
6. If `https://137-74-163-216.sslip.io` doesn't answer, check that 443 is open in the OVH network firewall, then read Caddy's log.

## Routine deploy

Every push to `main` deploys once the tests pass ([ADR-0009](../adr/0009-own-server-behind-caddy.md)). Work that isn't ready stays on a branch.

1. Push to `main`.
2. In GitHub *Actions*, the `test` job runs first, then `deploy`, which runs `deploy/deploy.sh` on the server: `git pull`, `uv sync`, restart. Migrations run before the app starts. The deploy waits for `/api/health`.
3. A red `deploy` job means the app didn't come back up. Read the logs (below).

**By hand**, for example when Actions is down: `ssh -t ngarmo@137.74.163.216 'sudo -iu travel bash /srv/travel-assistant/deploy/deploy.sh'`.

**Changes to the unit or `deploy/Caddyfile`** aren't applied by a deploy. Run `setup-server.sh` again from your own checkout: it shows the diff against the installed copy (the whole file, for a new one like `llama-server.service`) and asks before installing it, then restarts the app and Caddy. Read it before answering `y`: it is about to run as root. Never point root or Caddy straight at files in `/srv/travel-assistant`: `travel`, and so any push to `main`, can write there. Use `systemctl restart caddy`, not `reload`: the global Caddyfile has `admin off`, so `reload` doesn't work.

## Logs

- App: `journalctl -u travel-assistant -f`
- Model: `journalctl -u llama-server -f`. At start it logs `n_slots = 2, n_ctx_slot = 4096` ([ADR-0012](../adr/0012-two-llama-server-slots.md)).
- Caddy, including certificate errors: `journalctl -u caddy -f`

## Verify

1. Open `https://137-74-163-216.sslip.io/api/health` and expect `200`.
2. Open `/docs` and check the routes are there.
3. Run the brief's test in a private window: register a new account, create a trip, generate an itinerary and watch it stream word by word, log out, log back in, and find the trip and itinerary.
4. Log in as a second new account and check the first account's trip URL gives "Trip not found."
5. In Neon's SQL editor, `SELECT email, password_hash FROM users ORDER BY id DESC LIMIT 2;` shows Argon2 hashes.

## Roll back

- **Code:** `git revert` the bad commit and push to `main`; the deploy job ships the revert. If that's too slow, on the server run `sudo -iu travel git -C /srv/travel-assistant checkout <good sha>` and `systemctl restart travel-assistant`. Then run `sudo -iu travel git -C /srv/travel-assistant switch main` once `main` is fixed, or the next deploy's `git pull` fails.
- **Migration:** a rollback doesn't undo a migration. If the bad deploy changed the schema, run `uv run alembic downgrade -1` locally with `DATABASE_URL` set to the `production` branch's direct string, then roll back the code. Only downgrade migrations that don't drop data.

## Before the defence

- Open the URL and log in once to check it's up. There's no cold start, but the server could have rebooted or Neon's compute could be suspended.
- Have a test account ready with one trip and one saved itinerary, in case the model is slow or busy during the demo.
- `systemctl status llama-server` is active, and generate one itinerary before presenting.

## Gotchas

- Neon suspends idle compute, so the first query can fail on a stale connection: the engine uses `pool_pre_ping=True`.
- The pooled Neon string (with `-pooler` in the host) runs PgBouncer in transaction mode, which conflicts with psycopg's prepared statements. Use the direct string.
- `neon init` and `neon checkout` write the pooled string to `DATABASE_URL` in your local `.env`, and the direct one to `DATABASE_URL_UNPOOLED`. Copy the unpooled value into `DATABASE_URL` after running either.
- Don't `source /etc/travel-assistant.env` in bash to run something as the app: the Neon string has an unquoted `&`, so bash drops `DATABASE_URL` and the app quietly falls back to SQLite, creating an empty `dev.db` in the clone. systemd's `EnvironmentFile` reads it correctly. For a one-off query, parse the file in Python and set `os.environ` before importing `app`.
- `travel`'s shell must stay `/bin/bash`: the deploy key's forced command runs through it.
- `/etc/ssh/sshd_config.d/00-hardening.conf` has an `AllowUsers` line. It must list `travel`, or the CI deploy gets `Permission denied (publickey)`; sshd's log says `not listed in AllowUsers`. After editing it, run `sudo sshd -t && sudo systemctl reload ssh`. `setup-server.sh` warns when `travel` is missing.
- Keep `deploy_ed25519.pub` until step 4 has run. GitHub doesn't give the private half back, so a lost `.pub` means a new key pair and setting `DEPLOY_SSH_KEY` again.
- If `setup-server.sh` finds `/etc/travel-assistant.env`, it leaves it as it is and doesn't ask for the Neon string. To enter it again, delete the file and rerun the script; this also makes a new `JWT_SECRET`, which logs everyone out.
- If Caddy can't get a certificate, check that ports 80 and 443 are open in both ufw and the OVH network firewall.
- `setup-server.sh` installs `llama-server.service` from the server's clone, so push the commit that adds it (and let it deploy) before running the script.
- The app refuses to start with `LLM_PROVIDER=groq`, which servers set up before ADR-0010 still have. Since the push comes before the script, switch it by hand before pushing, or the deploy's restart fails: `sudo sed -i 's/^LLM_PROVIDER=groq$/LLM_PROVIDER=llama/' /etc/travel-assistant.env`. Until llama-server is installed, *Generate* answers `503`. `setup-server.sh` makes the same switch if it finds `groq`, and removes the `GROQ_` lines.
