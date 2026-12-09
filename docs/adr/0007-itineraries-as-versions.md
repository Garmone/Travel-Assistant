# ADR-0007: Store each generated itinerary as one text version under its trip

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The brief asks for at least three related tables with per-user data. Users will regenerate an itinerary several times with different instructions and want to compare the results. We must decide how model output is stored.

## Decision

Three tables: `users → trips → itineraries`. Each completed generation is one `itineraries` row holding the whole text (`content`), the instructions used, the model name, latency and token counts. Rows are never updated; a new generation adds a new version. Ownership of an itinerary goes through its trip's `user_id`.

## Alternatives considered

- **A fourth table `itinerary_days`, one row per day:** would allow per-day editing and nicer layouts, but needs the model to return structured JSON reliably, and parsing JSON while streaming it to the screen is fiddly and fragile with a free model.
- **One itinerary per trip, overwritten on regenerate:** simpler, but the user loses earlier versions they may have preferred.
- **Store the generation as chat messages (`messages` table):** prepares for chat refinement, which is out of scope, and makes "the itinerary" harder to find among messages.

## Consequences

- Streaming and storage stay simple: what the user sees is exactly what is saved.
- Latency and token counts per row give the data for the report's latency and cost section.
- No per-day editing or structured rendering; the output format is enforced only by the prompt.
- Ownership checks on itineraries always join through `trips`.
