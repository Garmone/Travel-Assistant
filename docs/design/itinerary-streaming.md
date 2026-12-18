# Design: itinerary streaming

How `POST /api/trips/{trip_id}/itineraries` turns a trip into a streamed, saved itinerary, and how every failure is reported. Product rules are in [PRD-0003](../prd/0003-itinerary-generation.md); the decisions behind this are [ADR-0010](../adr/0010-gemma-on-llama-server.md), [ADR-0006](../adr/0006-sse-streaming-save-on-completion.md) and [ADR-0007](../adr/0007-itineraries-as-versions.md).

## Flow

```mermaid
sequenceDiagram
    participant B as Browser (trip.js)
    participant A as FastAPI route
    participant D as Database
    participant L as LLM client (llama-server or fake)

    B->>A: POST /api/trips/7/itineraries {instructions}
    A->>A: get_current_user (cookie)
    A->>D: SELECT trip WHERE id=7 AND user_id=me
    alt not found / not yours
        A-->>B: 404 JSON error
    end
    A->>L: open_stream(prompt)
    alt busy / unreachable / error
        A-->>B: 429 / 503 / 502 JSON error
    end
    A-->>B: 200 text/event-stream
    loop each chunk
        L-->>A: text
        A-->>B: event: token
    end
    alt stream ends cleanly
        A->>D: INSERT itineraries (new session)
        A-->>B: event: done {itinerary_id}
    else model fails mid-stream
        A-->>B: event: error {code, message}
    end
```

## Components

- **`app/llm/base.py`:** `LLMClient` protocol with `async def open_stream(prompt) -> ChatStream`. A `Prompt` holds the messages and the trip's dates: the fake model needs the dates, and `LlamaClient` needs the day count for `max_tokens`. `open_stream` makes the request and raises before returning if the provider refuses it. `ChatStream` is an async iterator of text chunks; after iteration it exposes `usage` (`input_tokens`, `output_tokens`, may be `None`) and `model`. Errors are `LLMError` subclasses: `LLMUnavailable`, `LLMFailed`. llama-server has no rate limit, so a `429` only comes from the concurrency limit below.
- **`app/llm/llama.py`:** `LlamaClient` streams `POST {LLM_URL}/v1/chat/completions` from llama-server with `httpx` (`stream: true`, `chat_template_kwargs: {"enable_thinking": false}`) and parses its `data:` lines. A connection error or a `503` (model still loading) → `LLMUnavailable`; any other non-`200` or a read timeout → `LLMFailed`. Reads token counts from the final chunk's `usage` (or `timings`). Connect timeout a few seconds; read timeout around 60 s between chunks, since a whole itinerary takes 25–45 s. It sends `max_tokens` = 150 × trip days + 300 (2400 for the 14-day maximum): the benchmark's plans used about 100–130 tokens per day, so long trips aren't cut off and a runaway answer still stops.
- **Concurrency limit (`app/llm/slots.py`):** the CPU is shared, so a `GenerationSlots` counter (limit 2) is taken before the model is called. If no slot is free, the route answers `429 llm_busy` straight away instead of queueing the user behind someone else's itinerary. It is a plain counter, not an `asyncio.Semaphore`, because nothing ever waits for a slot. The slot is given back by the response itself (`SlotStreamingResponse`), however it ends: finished, failed, or the browser went away. The fake client goes through the same limit, so tests can cover it. Each generation needs room for its prompt plus up to 2400 output tokens, about 3000 tokens, and two can run at once. Before shipping, check how llama-server splits `-c 4096` between its slots. If both share it, run it with `-np 2 -c 8192` after measuring the extra RAM; that changes ADR-0010's flags, so it gets a new ADR.
- **`app/llm/fake.py`:** `FakeClient` yields a fixed itinerary built from the prompt's dates, a few words at a time with a ~20 ms delay. `FailingFakeClient` yields a few chunks then raises `LLMFailed`, for tests.
- **`app/llm/prompts.py`:** `build_prompt(trip, instructions)` returns the `Prompt`: system and user messages. Trip fields and instructions go inside `<trip>` and `<instructions>` tags in the user message, and the system prompt says to treat them as data.
- **`app/llm/__init__.py`:** `get_llm_client()`, the dependency that picks the client from `LLM_PROVIDER`. Until `LlamaClient` exists, any provider but `fake` gets a client that always raises `LLMUnavailable` (`503`).
- **`app/routers/itineraries.py`:** the route described below.
- **`static/js/itinerary.js`:** sends the request, parses the stream and lists the saved versions; `trip.js` sets it up once the trip has loaded.

## The route

1. Validate the body (`instructions`: optional, max 500 chars).
2. Load the trip filtered by the current user, or raise `404 trip_not_found`. Build the `Prompt` (plain values) and close the request's DB session. This runs in a thread, since the database calls block.
3. Take a generation slot or answer `429`. Start a timer and `await llm.open_stream(prompt)`. Map `LLMError` to a JSON error response here, before any byte of the stream is sent.
4. Return `StreamingResponse(generator(), media_type="text/event-stream")` with `Cache-Control: no-cache` and `X-Accel-Buffering: no`.
5. In the generator: for each chunk, append it to a buffer and yield a `token` event. On clean end, stop the timer, open a **new** session from `get_session_factory()` (`SessionLocal`, overridden in tests), insert the itinerary in a thread, commit, and yield `done`. On `LLMError` mid-stream (including an empty answer), log it and yield `error` with `llm_failed`; on any other exception, `internal_error`. Insert nothing either way.

The insert uses its own session because the request-scoped dependency session may already be closed when the generator runs.

## Event format

Each event is `event: <type>\ndata: <json>\n\n`. Data is always JSON so newlines in the text don't break framing.

```
event: token
data: {"text": "Day 1 — Mon 14 Jun\n"}

event: done
data: {"itinerary_id": 42, "latency_ms": 3120}

event: error
data: {"code": "llm_failed", "message": "The AI service failed to respond. Try again."}
```

Exactly one `done` or `error` ends every stream that started.

## Failures

| When | What happens | Status / event | Message to the user |
|---|---|---|---|
| Not logged in | Dependency rejects | `401 not_authenticated` | Redirect to login |
| Trip missing or someone else's | Ownership filter finds nothing | `404 trip_not_found` | "Trip not found." |
| Instructions too long | Pydantic | `422` | Shown under the field |
| llama-server not running or still loading | `open_stream` raises `LLMUnavailable` | `503 llm_unavailable` | "The AI service is not available right now." |
| Both generation slots in use | `GenerationSlots` has no free slot | `429 llm_busy` | "The AI service is busy right now. Try again in a minute." |
| llama-server errors before streaming | `open_stream` raises `LLMFailed` | `502 llm_failed` | "The AI service failed to respond. Try again." |
| Error during the stream | Generator catches it | `event: error` | Same as above; partial text kept and marked "Not saved" |
| User closes the tab | Generator is cancelled | none | Nothing saved |

## Front-end

- `fetch()` with `method: "POST"`, JSON body, `credentials: "same-origin"`. If `!response.ok`, read the JSON error and show its message.
- Otherwise read `response.body.getReader()`, decode with `TextDecoder`, split the buffer on blank lines, parse `event:` and `data:` lines, and dispatch: `token` → append `text` to the output with `textContent +=`; `done` → status "Saved", reload the versions list; `error` → show the message.
- If the stream ends with neither `done` nor `error`, treat it as an error ("Connection lost. The itinerary was not saved.").
- While generating, the button is disabled and `aria-busy="true"` is set on the output; the status line is `aria-live="polite"`.

## Measuring latency for the report

A script in `scripts/measure_latency.py` calls the deployed endpoint (or llama-server directly) 20 times with the same trip, records time to first token and total time, and prints median and 95th percentile. Use a new prompt each time, or llama-server's prompt cache makes the first token look faster than it is. There is no per-token price: the model runs on a server we already have, so the cost per request is close to zero. For comparison, the report prices the same average token counts at Groq's rates for Llama 3.3 70B, the alternative rejected in ADR-0010. Check the current price when writing the report. The token counts saved on each itinerary row confirm the averages. The benchmark in [ADR-0010](../adr/0010-gemma-on-llama-server.md) gives the expected range.

## Risks

- **Proxy buffering** could deliver the stream in one block. Caddy flushes `text/event-stream` responses immediately ([ADR-0009](../adr/0009-own-server-behind-caddy.md)); the headers above and not adding `GZipMiddleware` keep it that way. Check on the deployed app.
- **Slow generation on a shared CPU.** An itinerary takes 25–45 s, and two at once each run at about half speed. Streaming keeps the page alive; the concurrency limit stops a third user from making both slower.
- **Invented places.** A 4B model sometimes names places that don't exist or are in another city. The page says to check places before going. Whether the system prompt also tells it to name only places it is sure of depends on an A/B test ([PRD-0003](../prd/0003-itinerary-generation.md), open questions).
- **Prompt injection** through trip fields or instructions can only change the itinerary text the same user sees, which is rendered as plain text. Low impact.
- **Model ignores the output format.** Acceptable; the text is still shown and saved as-is.
