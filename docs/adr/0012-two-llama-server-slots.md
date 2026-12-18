# ADR-0012: Two llama-server slots with 4096 tokens each

- **Status:** Accepted
- **Date:** 2026-12-18

## Context

The app runs at most two generations at once ([streaming design](../design/itinerary-streaming.md), concurrency limit). Each needs room for its prompt (about 250 tokens) plus up to 2400 output tokens for a 14-day trip, so about 3000 tokens of context.

[ADR-0010](0010-gemma-on-llama-server.md) runs llama-server with the benchmark's flags, `-t 4 -c 4096 --jinja`, and no `-np`. In llama.cpp release b13378, `-np` left at its default (auto) means 4 slots that share one KV cache of 4096 tokens (`common/arg.cpp` and `tools/server/server.cpp` at tag b13378: "n_parallel is set to auto, using n_parallel = 4 and kv_unified = true"). One long itinerary fits, but two long ones at the same time need about 6000 tokens, and the second would fail partway through.

## Decision

Start llama-server with **`-np 2 -c 8192`** instead of `-c 4096`. With `-np` set, the cache isn't unified, so each of the 2 slots gets its own 4096 tokens, and llama-server never runs more generations than the app allows. The other flags stay as ADR-0010 has them.

## Alternatives considered

- **Keep `-c 4096`:** fine for one user, but two long trips at once would end in an error.
- **`-np 2 -c 6144`:** about 3000 tokens a slot, just enough. It saves little memory and leaves no margin if a prompt grows.
- **One slot (`-np 1`) and an app limit of 1:** no shared context to worry about, but a second user would get `429` while anyone else is generating, for up to 45 s.

## Consequences

- Two users can each generate a 14-day itinerary at the same time without running out of context.
- The KV cache doubles. Gemma 4 E4B uses sliding-window attention in most layers, so the extra cache should be tens of MB, not GB. On the server (2026-12-18, `-np 2 -c 8192`), llama-server uses about 2.5 GB of its own memory (`RssAnon`), plus about 3.5 GB of the memory-mapped model file, which the kernel can drop from cache when it needs room. `free -h` shows 3.0 GiB used of 7.6 GiB, with 4.5 GiB available.
- The app's limit (`GenerationSlots(limit=2)`) and llama-server's `-np 2` must change together.
- The latency benchmark in ADR-0010 used `-c 4096`; one generation at a time runs at the same speed with these flags.
