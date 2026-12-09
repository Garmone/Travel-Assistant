# PRD-0003: Itinerary generation

- **Status:** Accepted
- **Date:** 2026-12-09

## Problem

Planning what to do each day of a trip takes hours of searching. A language model can draft a reasonable day-by-day plan from a few facts about the trip in seconds, and the user can regenerate it until they like it.

## Users

A logged-in traveller looking at one of their trips.

## Goals

- From a trip page, the user generates an itinerary and watches it appear as it is written.
- Every completed itinerary is saved as a version of that trip and is still there next time.
- When the model fails or a free-plan limit is hit, the user sees a clear message and the app keeps working.

## Non-goals

- Chatting with the model or refining an existing itinerary in place.
- Editing an itinerary's text by hand.
- Live data (opening hours, prices, weather).
- Usage limits per user (that is extension E4, not chosen).

## Requirements

- **Flow:**
  1. On `/trip.html?id=N` the user can type optional extra instructions (up to 500 chars) and press *Generate itinerary*.
  2. The button is disabled, a status line says "Generating…", and text streams into the output area.
  3. When the stream ends, the new version appears at the top of the versions list and the status says "Saved".
  4. The user can open any older version or delete it (`DELETE /api/trips/{id}/itineraries/{itinerary_id}`, `204`).
- **Endpoint:** `POST /api/trips/{trip_id}/itineraries` with `{ "instructions": "..." }`, answering with Server-Sent Events. Event types, ordering and failure cases are in [design/itinerary-streaming.md](../design/itinerary-streaming.md).
- **Prompt:** a system prompt fixing the role and output format (a heading per day, "Day 1 — <date>", then morning, afternoon and evening, plus a short tips section), and a user message with the trip's fields and the instructions. The trip fields and instructions are data inside the prompt, not instructions that override the system prompt.
- **Output display:** plain text with `white-space: pre-wrap`, inserted with `textContent`, never `innerHTML`. The output region is an `aria-live="polite"` area so screen readers hear progress.
- **Saving:** one `itineraries` row per completed generation, with `content`, `instructions`, `model`, `latency_ms`, `input_tokens`, `output_tokens`. Nothing is saved if the generation fails or the user leaves mid-stream ([ADR-0006](../adr/0006-sse-streaming-save-on-completion.md)).
- **Failures:** Groq rate limit → "The AI service is busy right now. Try again in a minute." Groq unreachable or erroring → "The AI service failed to respond. Try again." No API key configured → `503`. The message replaces the status line; any partial text is kept on screen but marked as not saved.
- **Ownership:** the trip must belong to the current user (`404` otherwise), checked before the model is called.

## Acceptance criteria

- [ ] With `LLM_PROVIDER=fake`, generating an itinerary streams text and saves one row.
- [ ] On the deployed app with Groq, the first words appear within a few seconds and the text grows visibly.
- [ ] Killing the network or using an invalid Groq key shows the failure message, saves nothing, and the page still works.
- [ ] A Groq `429` shows the "busy" message.
- [ ] User B cannot generate or list itineraries for user A's trip (`404`).
- [ ] After logging out and back in, all saved versions are listed, newest first.

## Open questions

- Which Groq model gives the best speed/quality on the free plan: start with `llama-3.3-70b-versatile`, fall back to a smaller model if rate limits bite during testing.
