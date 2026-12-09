# ADR-0006: Stream with Server-Sent Events; save the itinerary only when it completes

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The brief requires the answer to appear while it is generated and a model failure to give a clear message, not a crash. A generation can fail halfway (rate limit, network, user closes the tab). We have to decide how chunks reach the browser and when the result becomes a database row.

## Decision

`POST /api/trips/{id}/itineraries` returns `text/event-stream`. It sends `token` events with text chunks, then exactly one final event: `done` (with the saved itinerary's id) or `error` (with a code and message). The `itineraries` row is inserted only after the model's stream ends successfully. Errors that happen before streaming starts (trip not found, model unreachable, rate limit) return a normal JSON error with the right status code instead. The browser reads the stream with `fetch()` and a `ReadableStream`, since `EventSource` only supports `GET`.

## Alternatives considered

- **Plain chunked text (`StreamingResponse` of raw text):** less code, but once the `200` is sent there is no clean way to tell the browser that the model failed or what was saved.
- **Create the row first with `status = generating`, update it at the end:** the user could see in-progress rows after a reload, but we'd need a status column, a `failed` state, and cleanup of rows left behind by crashes.
- **WebSockets:** two-way, which we don't need, and harder to authenticate and test than an HTTP request.
- **No streaming, return the full text:** fails requirement C5.

## Consequences

- A failed or abandoned generation leaves nothing in the database, so there are no half-written itineraries to handle anywhere else.
- The front-end has one small SSE parser and a clear end state for every request.
- If the user closes the tab mid-stream, the work is lost; acceptable since regenerating is one click.
- The route holds a database session open only for the ownership check and the final insert, not during the stream.
