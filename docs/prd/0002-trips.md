# PRD-0002: Trips

- **Status:** Shipped
- **Date:** 2026-12-09

## Problem

The model needs structured input to plan a good itinerary, and the user needs somewhere to keep the trips they are planning. A trip is that input and the container for its itineraries.

## Users

A logged-in traveller planning one or more trips.

## Goals

- A traveller can create, list, view, edit and delete their own trips.
- Nobody can see or change another traveller's trips, even by guessing IDs.

## Non-goals

- Sharing a trip with other users.
- Multi-destination trips; one destination per trip.
- Real prices, bookings or maps.

## Requirements

- **List:** `/trips.html` shows the user's trips (title, destination, dates), newest first, from `GET /api/trips`. Empty state invites them to create one.
- **Create:** a form on the same page → `POST /api/trips` → `201`, then go to `/trip.html?id=N`.
- **View and edit:** `/trip.html?id=N` loads `GET /api/trips/{id}`; an edit form sends `PATCH /api/trips/{id}` with only the changed fields.
- **Delete:** a button with a confirmation step → `DELETE /api/trips/{id}` → `204`, back to the list. Its itineraries go with it.
- **Fields and validation:**
  - `title` 1–100 chars, required
  - `destination` 1–100 chars, required
  - `start_date`, `end_date` required; `end_date >= start_date`; at most 14 days
  - `travellers` 1–20, default 1
  - `budget` one of `budget`, `mid`, `luxury`, default `mid`
  - `interests` up to 300 chars, optional (free text, e.g. "food, museums, hiking")
  - `notes` up to 1000 chars, optional
- **Ownership:** every query filters on `trips.user_id = current_user.id`. A trip that exists but belongs to someone else returns `404 trip_not_found`, the same as one that doesn't exist.
- **Data:** table `trips` as in the README data model, `user_id` FK to `users.id` with `ON DELETE CASCADE`, index on `user_id`.

## Acceptance criteria

- [x] A new user sees an empty list, creates a trip, and finds it after logging out and back in.
- [x] User B requesting user A's trip ID with `GET`, `PATCH` or `DELETE` gets `404` and A's trip is unchanged.
- [x] An end date before the start date, or a trip longer than 14 days, returns `422` with a message shown next to the field.
- [ ] Deleting a trip also removes its itineraries. (Cascade is in the schema; test it once itineraries exist.)
- [ ] The whole flow works with the keyboard alone.

The keyboard item needs a check in a browser.

## Open questions

- None.
