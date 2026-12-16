# Roadmap

What comes next, in order. One line per item; link a PRD once one exists.
When an item ships, delete it here and add it to `CHANGELOG.md`.

Last reviewed: 2026-12-16

Deadlines: **M2** Fri 11 Dec (login and one page at a public URL) · **Defence** Tue 15 or Wed 16 Dec · **Code and report** Tue 22 Dec, 23:59.

## Now

- **First deploy to our server** ([ADR-0009](adr/0009-own-server-behind-caddy.md)). Accounts and trips are built and tested. The `deploy/` files, the CI deploy job and the [runbook](runbooks/deploy.md) are pushed, and the deploy secrets are set. The Neon project exists, with a `production` and a `dev` branch. The server itself isn't set up yet, so https://137-74-163-216.sslip.io doesn't answer. The CI `deploy` job is skipped until the `DEPLOY_ENABLED` repository variable is set.
  Next step: run `deploy/setup-server.sh` with sudo (runbook step 4) and give it the `production` branch's direct string, set `DEPLOY_ENABLED` (step 5), then the verify steps. Leave its Groq key prompt empty: the model will run on our server instead ([ADR-0010](adr/0010-gemma-on-llama-server.md)), and nothing calls it yet. Blocker: the sudo password on the server (only the owner has it).

## Next

- Model on the server ([ADR-0010](adr/0010-gemma-on-llama-server.md)), decided but not built:
  - `setup-server.sh`: a 2 GB swap file; download llama.cpp b13378 and Gemma 4 E4B Q4_0, checked against pinned sha256 sums; a `deploy/llama-server.service` unit on `127.0.0.1:8081` (`-t 4 -c 4096 --jinja`); drop the Groq prompt and write `LLM_PROVIDER=llama`. First check that each of the 2 generation slots gets about 3000 tokens of context ([streaming design](design/itinerary-streaming.md), concurrency limit).
  - `config.py`, `.env.example`: `LLM_PROVIDER=fake|llama` and `LLM_URL`; remove the `GROQ_*` settings. The README settings table already shows the new ones.
  - The runbook's *Pending* note goes, and its logs section gets `journalctl -u llama-server`.
- Itinerary generation with SSE streaming, fake model first, then llama-server ([PRD-0003](prd/0003-itinerary-generation.md)). Then the A/B test of the "only real places" prompt rule (PRD-0003, open questions).
- Grow the tests with each feature until PRD-0004's list is covered (trips, ownership, streaming, model failure); CI already runs them on every push ([PRD-0004](prd/0004-tests-and-ci.md)).
- Latency script: 20 timed model calls on the deployed app, median and p95; cost is the server's, with Groq's Llama 3.3 70B per-token price for comparison (report section). ADR-0010 has the benchmark to compare against.
- Defence prep: run the brief's test on the live URL with a new account, check the server is up before presenting, split who explains what.
- Report (max 8 pages, PDF): architecture diagram, three decisions (ADR-0004, 0006, 0010), latency/cost, two-more-weeks, who did what, AI-use declaration.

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
