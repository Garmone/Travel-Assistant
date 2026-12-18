# ADR-0010: Gemma 4 E4B on our server, a fake model for tests

- **Status:** Accepted. The llama-server flags are changed by [ADR-0012](0012-two-llama-server-slots.md)
- **Date:** 2026-12-16

## Context

The first plan was Groq's hosted API, because Render's free plan couldn't run a model. Since [ADR-0009](0009-own-server-behind-caddy.md) the app runs on our own server, and the server has enough room for a small model. A model on the server needs no account or API key, has no free-plan rate limit to hit during the demo, and sends no trip data to a third party. A Groq key was never created.

The server has no GPU: 7.6 GB of RAM, and the model gets 4 CPU threads. We measured four small models on it with llama.cpp's `llama-server` (release b13378, 4-bit GGUF files, `-t 4 -c 4096`, thinking turned off, at most 1500 output tokens), using the same prompt the app will use: a day-by-day plan in plain text with morning, afternoon, evening and a tip.

**Round 1:** one trip (Lisbon, 5 days), one run per model.

| Model | First token | Total | Output tokens | Generation | RAM |
|---|---|---|---|---|---|
| Gemma 4 E2B (Q4_0) | 0.7 s | 21 s | 451 | 22.0 tok/s | 3.8 GB |
| Granite 4.1 3B (Q4_K_M) | 2.6 s | 48 s | 663 | 14.5 tok/s | 3.8 GB |
| SmolLM3 3B (Q4_K_M) | 3.0 s | 57 s | 910 | 16.8 tok/s | 3.4 GB |
| Qwen3.5 4B (Q4_K_M) | 3.6 s | 60 s | 663 | 11.7 tok/s | 4.4 GB |

Granite and Qwen invented or misplaced places ("Belcanto, a historic bakery in Alfama", a "Foodhallen" food hall, "Baixa Chiosa", the Jerónimos Monastery "near" Alfama). SmolLM3 answered in Markdown although the prompt asked for plain text, and was the longest. Gemma 4 E2B was the fastest and its places were real, but its plan was generic. That left the two Gemma 4 sizes.

**Round 2:** Gemma 4 E2B against E4B (both Q4_0) on three trips with different constraints (Zaragoza 3 days with a half-day trip; Ljubljana 4 days, low budget, vegetarian, no car; Kyoto 4 days with a child and short walks), two runs each.

| Model | First token | Total (mean, range) | Output tokens (mean) | Generation | RAM |
|---|---|---|---|---|---|
| Gemma 4 E2B | 0.1–0.7 s | 20 s (13–27 s) | 457 | 23.4 tok/s | 3.9 GB |
| Gemma 4 E4B | 0.2–2.4 s | 33 s (24–46 s) | 394 | 12.5 tok/s | 5.5–5.7 GB |

The shortest first-token times are second runs, where llama-server reused the cached prompt. On a new prompt E4B takes 1.2–2.4 s.

- **E2B** wrote 6 days for the 4-day Ljubljana trip in both runs, and put Zaragoza's tapas in "El Born" and "La Latina", which are neighbourhoods of Barcelona and Madrid.
- **E4B** kept every day count right and followed the constraints better (the child and the crowds in Kyoto, the budget and no car in Ljubljana). It still made mistakes in the less-known city: Zaragoza's "Plaza del Torico" is in Teruel, and it called the Aljafería a Gothic palace in a park.

## Decision

Run **Gemma 4 E4B (Q4_0)** on the server with `llama-server` from llama.cpp release b13378. The model file is Google's quantization-aware Q4_0 build, `gemma-4-E4B_q4_0-it.gguf` from `google/gemma-4-E4B-it-qat-q4_0-gguf` on Hugging Face. Both the release and the model file are downloaded by the setup script and checked against pinned sha256 sums.

- `llama-server` runs as its own systemd service, listening only on `127.0.0.1:8081`, with the benchmarked flags: `-t 4 -c 4096 --jinja`. ([ADR-0012](0012-two-llama-server-slots.md) changes `-c 4096` to `-np 2 -c 8192`.)
- Add a 2 GB swap file. The model uses about 5.6 GB of the 7.6 GB, so uvicorn, Caddy and the OS have little left without it.
- Routers use the model only through a small interface in `app/llm/base.py`: an async generator that yields text chunks and, at the end, the token usage. `LLM_PROVIDER` picks the implementation at startup.
- `FakeClient` in `app/llm/fake.py` yields a canned itinerary word by word with a short delay, and a variant raises an error for failure tests. Tests, CI and offline development use it.
- `LlamaClient` in `app/llm/llama.py` calls llama-server's OpenAI-compatible `POST /v1/chat/completions` with `stream: true` and thinking turned off, using `httpx`, which `fastapi[standard]` already installs, so the `groq` SDK is never added.
- Settings: `LLM_PROVIDER=fake|llama` and `LLM_URL` (default `http://127.0.0.1:8081`). There is no API key.
- The database stays on Neon ([ADR-0009](0009-own-server-behind-caddy.md)).

## Alternatives considered

- **Groq:** a 70B model, much faster and better, but it needs an account and a key, has free-plan rate limits that could hit during the demo, and sends trip data to a third party.
- **Ollama:** easier to install, but it wraps the same llama.cpp engine and adds a daemon and its own model store. `llama-server` is one binary and serves the same OpenAI-compatible API.
- **Gemma 4 E2B:** about 1.7 times faster and 1.7 GB smaller, but it got day counts wrong and moved places between cities.
- **Qwen3.5 4B, SmolLM3 3B, Granite 4.1 3B:** slower than Gemma 4 E2B, and either invented places (Qwen, Granite) or ignored the format (SmolLM3).

## Consequences

- No API key, no rate limit and no per-token cost. Trip data stays on our server.
- Tests are fast, free and deterministic, and CI needs no secrets. The fake model shows neither real latency nor quality, so the latency figures must come from llama-server.
- An itinerary takes about 25–45 s to finish. The first words appear in 1–3 s, so streaming matters even more than it did with Groq.
- Users share the CPU. Two generations at once each run at roughly half speed, so the app limits how many run at the same time and answers `429` "busy" when the limit is reached ([streaming design](../design/itinerary-streaming.md)).
- A 4B model invents or misplaces places, mostly in smaller cities. The page shows a note to check places before going, and the system prompt gets a rule to name only places it is sure of (to be tested).
- The server's RAM is nearly full. Memory goes into the swap file before the kernel kills a process, but a model swapped out to disk is very slow.
- We maintain one more service: model and llama.cpp updates are manual, and pinned by version and checksum.
- The latency figures for the report come from our server, and there is no per-request price to quote.
