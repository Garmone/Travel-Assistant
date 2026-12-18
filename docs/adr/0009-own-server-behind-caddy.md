# ADR-0009: Host on our own server behind Caddy

- **Status:** Accepted
- **Date:** 2026-12-16

## Context

[ADR-0002](0002-stack.md) chose Render's free web service, the tool the brief suggests. Two things count against it. First, the free plan sleeps after 15 idle minutes, and the next request then takes about a minute, which is a risk in a live demo. Second, Render's proxy could buffer the itinerary stream and deliver it in one block ([streaming design](../design/itinerary-streaming.md)). A group member has access to a Linux server (137.74.163.216) owned by someone outside the group. It runs Caddy and costs the course nothing. The brief requires a public HTTPS URL and a managed database (C7), not a specific host.

## Decision

Run the app on that server. systemd manages uvicorn, which listens only on `127.0.0.1:8000`. Caddy sits in front at `https://137-74-163-216.sslip.io` and handles HTTPS. The database stays on Neon. After the tests pass on a push to `main`, GitHub Actions deploys over SSH with a key that can only run `deploy/deploy.sh`. Work that isn't ready stays on a branch.

## Alternatives considered

- **Render free web service:** no server to maintain and deploys on push, but cold starts and possible SSE buffering.
- **nginx instead of Caddy:** needs certbot and explicit `proxy_buffering off` for SSE. Caddy is already installed, gets the certificate itself and flushes event streams by default.
- **Postgres on the same server:** fewer accounts, but the brief asks for a managed database, not one inside the server.
- **Manual deploys** (by hand over SSH, or a workflow started by hand): a push to `main` by mistake can't change the live app, but someone has to remember to deploy after each merge, and any member with write access can start one anyway.

## Consequences

- The app never sleeps, and streaming works the same as locally.
- We maintain the server: OS updates, the firewall, disk space. The certificate renews itself.
- The deploy files (`deploy/`) are in the repo, so every member can read and explain them. The repo on the server is writable by the app user, so root and Caddy only load copies of these files from `/etc`, installed after a reviewed diff.
- Whatever is on `main` and passes the tests is live a minute later. A bad push is fixed by reverting it (deploy runbook, *Roll back*).
- The server's owner has root, so they can read `/etc/travel-assistant.env` (the Neon string and `JWT_SECRET`), the code and every user's data. We accept that and trust them as we would a cloud host. If that changes, rotate the database password and `JWT_SECRET`.
- If the server is down, so is the app. There is no automatic failover.
- `sslip.io` is a free third-party DNS service. If it stops answering, the fix is a real domain pointing at the same IP plus a one-line Caddyfile change.
