# Roadmap

What comes next, in order. One line per item; link a PRD once one exists.
When an item ships, delete it here and add it to `CHANGELOG.md`.

Last reviewed: 2026-12-18

Deadlines: **M2** Fri 11 Dec (login and one page at a public URL) · **Defence** Tue 15 or Wed 16 Dec · **Code and report** Tue 22 Dec, 23:59.

## Now

- **Model on the server** ([ADR-0010](adr/0010-gemma-on-llama-server.md)). Itinerary generation works end to end with the fake model ([PRD-0003](prd/0003-itinerary-generation.md)); on the live site, *Generate* answers `503` "not available" until this lands, because the server's `LLM_PROVIDER` is still `groq`.
  - `setup-server.sh`: a 2 GB swap file; download llama.cpp b13378 and Gemma 4 E4B Q4_0, checked against pinned sha256 sums; a `deploy/llama-server.service` unit on `127.0.0.1:8081` (`-t 4 -c 4096 --jinja`); drop the Groq prompt and write `LLM_PROVIDER=llama`. First check that each of the 2 generation slots gets about 3000 tokens of context ([streaming design](design/itinerary-streaming.md), concurrency limit).
  - `app/llm/llama.py` (`LlamaClient`) and `get_llm_client()` in `app/llm/__init__.py`; `config.py`, `.env.example`: `LLM_PROVIDER=fake|llama` and `LLM_URL`; remove the `GROQ_*` settings. The README settings table already shows the new ones.
  - The runbook's *Pending* note goes, and its logs section gets `journalctl -u llama-server`.
  Next step: write `LlamaClient` with tests against a fake llama-server response (no real model in tests), then the setup script. Still open: check the trip page's streaming in a browser on the live URL (Caddy buffering), and the runbook's verify steps 3–5 (the brief's test with new accounts, the ownership check, Argon2 hashes in Neon).

## Next

- Itinerary generation on llama-server: check PRD-0003's remaining acceptance criteria on the live app ([PRD-0003](prd/0003-itinerary-generation.md)). Then the A/B test of the "only real places" prompt rule (PRD-0003, open questions).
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
