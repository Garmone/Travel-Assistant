# Roadmap

What comes next, in order. One line per item; link a PRD once one exists.
When an item ships, delete it here and add it to `CHANGELOG.md`.

Last reviewed: 2026-12-16

Deadlines: **M2** Fri 11 Dec (login and one page at a public URL) · **Defence** Tue 15 or Wed 16 Dec · **Code and report** Tue 22 Dec, 23:59.

## Now

- **M2 skeleton, due Fri 11 Dec.** Code done and tested locally: project setup, `users` table + first migration, register/login/logout/me ([PRD-0001](prd/0001-accounts.md)), shared error format, health route, landing, login, register and empty trips pages, auth tests.
  Trips CRUD is also done ([PRD-0002](prd/0002-trips.md)), checked in a browser.
  Hosting moved from Render to our own server at https://137-74-163-216.sslip.io ([ADR-0009](adr/0009-own-server-behind-caddy.md)). The `deploy/` files, CI deploy job and [runbook](runbooks/deploy.md) are written.
  Next step: commit and push, set the deploy secrets, run `deploy/setup-server.sh` with sudo (runbook), then the verify steps. Blockers: a Neon project and a Groq key; the sudo password on the server (only the owner has it).

## Next

- Itinerary generation with SSE streaming, fake model first, then Groq ([PRD-0003](prd/0003-itinerary-generation.md)).
- Grow the tests with each feature until PRD-0004's list is covered (trips, ownership, streaming, model failure); CI already runs them on every push ([PRD-0004](prd/0004-tests-and-ci.md)).
- Latency script: 20 timed model calls, median and p95, plus cost per request at Groq paid prices (report section).
- Defence prep: run the brief's test on the live URL with a new account, check the server is up before presenting, split who explains what.
- Report (max 8 pages, PDF): architecture diagram, three decisions, latency/cost, two-more-weeks, who did what, AI-use declaration.

## Later

- Print-friendly itinerary page (`@media print`).
- Manual editing of an itinerary's text.
- Refining an itinerary by chatting with the model.

## Decided against

Kept so they aren't proposed again. The reasons are in the ADRs.

- Admin role ([ADR-0008](adr/0008-single-user-role.md)).
- Storing each itinerary day as a row ([ADR-0007](adr/0007-itineraries-as-versions.md)).
- A front-end framework ([ADR-0003](adr/0003-vanilla-frontend-served-by-fastapi.md)).
- Extensions E1, E2 and E4: the brief allows only one, and we chose E3.
