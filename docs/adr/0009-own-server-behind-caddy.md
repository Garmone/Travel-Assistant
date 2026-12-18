# ADR-0009: Host on our own server behind Caddy

- **Status:** Accepted. Deploy trigger superseded by [ADR-0011](0011-manual-deploys.md)
- **Date:** 2026-12-16

## Context

[ADR-0002](0002-stack.md) chose Render's free web service, the tool the brief suggests. Two things count against it. First, the free plan sleeps after 15 idle minutes, and the next request then takes about a minute, which is a risk in a live demo. Second, Render's proxy could buffer the itinerary stream and deliver it in one block ([streaming design](../design/itinerary-streaming.md)). A group member already has a Linux server (137.74.163.216) that runs Caddy and costs the course nothing. The brief requires a public HTTPS URL and a managed database (C7), not a specific host.

## Decision

Run the app on that server. systemd manages uvicorn, which listens only on `127.0.0.1:8000`. Caddy sits in front at `https://137-74-163-216.sslip.io` and handles HTTPS. The database stays on Neon. After the tests pass on `main`, GitHub Actions deploys over SSH with a key that can only run `deploy/deploy.sh`.

## Alternatives considered

- **Render free web service:** no server to maintain and deploys on push, but cold starts and possible SSE buffering.
- **nginx instead of Caddy:** needs certbot and explicit `proxy_buffering off` for SSE. Caddy is already installed, gets the certificate itself and flushes event streams by default.
- **Postgres on the same server:** fewer accounts, but the brief asks for a managed database, not one inside the server.
- **Manual deploys over SSH:** no CI change, but someone has to remember to deploy after each merge.

## Consequences

- The app never sleeps, and streaming works the same as locally.
- We maintain the server: OS updates, the firewall, disk space. The certificate renews itself.
- The deploy files (`deploy/`) are in the repo, so every member can read and explain them. The repo on the server is writable by the app user, so root and Caddy only load copies of these files from `/etc`, installed after a reviewed diff.
- If the server is down, so is the app. There is no automatic failover.
- `sslip.io` is a free third-party DNS service. If it stops answering, the fix is a real domain pointing at the same IP plus a one-line Caddyfile change.
