# ADR-0001: Record decisions as ADRs

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Three people build this app in a few days and each must defend any part of it individually. The report also asks for three design decisions, each with the alternative we rejected and why. Decisions made in chat or in someone's head are lost by the defence.

## Decision

Every hard-to-reverse decision gets a short Architecture Decision Record in `docs/adr/`, numbered in order, with the alternatives considered.

## Alternatives considered

- **Decisions in the README only:** the README already carries the design the brief asks for; adding the reasoning would make it long and mix "what" with "why".
- **Nothing written down:** fastest now, but the report section and the defence questions would have to be reconstructed from memory.

## Consequences

- The report's design-decisions section can be written straight from the ADRs.
- Any member can read why something is the way it is before the defence.
- A small cost per decision, and accepted ADRs must not be edited; a change needs a new ADR.
