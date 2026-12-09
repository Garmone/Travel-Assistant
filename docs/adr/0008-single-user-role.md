# ADR-0008: A single user role, no admin

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

We considered adding an admin role next to the traveller. The brief's test says that after a user signs up and saves data, "nobody else can see that data". An admin who can read trips would break that test, and an admin limited to aggregate statistics adds authorisation logic and a page that the brief doesn't reward.

## Decision

There is one role. Every user is a traveller and can only see and change their own trips and itineraries. No route reads data across users.

## Alternatives considered

- **Admin with access to all trips:** contradicts the brief's privacy test.
- **Admin with aggregate statistics only (counts, average latency):** keeps privacy, but costs a role column, a protected page and its tests, with time we need for the core and E3.
- **Admin who can disable accounts:** same cost plus an `is_active` flag checked on every login.

## Consequences

- Authorisation is a single rule, "filter by the current user", which is easy to test and to explain.
- No `role` column in `users`.
- Usage numbers for the report come from querying the `itineraries` table directly, not from an admin page.
