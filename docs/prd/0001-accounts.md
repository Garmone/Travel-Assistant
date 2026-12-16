# PRD-0001: Accounts

- **Status:** Shipped
- **Date:** 2026-12-09

## Problem

Trips and itineraries are personal. Without accounts there is no way to keep a user's data between visits or to keep it away from other people, which is the core test in the brief.

## Users

Any traveller, the first time they open the app and every time they come back.

## Goals

- A new visitor can register, log in, and log out.
- After logging in, they stay logged in across page loads until they log out or the session expires.
- Passwords are never stored or logged in plain text.

## Non-goals

- Password reset, email verification, social login.
- Changing email or password, deleting the account from the UI.
- Roles ([ADR-0008](../adr/0008-single-user-role.md)).

## Requirements

- **Register:** email + password on `/register.html` → `POST /api/auth/register`. Email is normalised to lower case and must be unique (`409 email_taken`). Password at least 8 characters (`422`). On success, `201` and the user is logged in straight away (cookie set), then sent to `/trips.html`.
- **Log in:** `POST /api/auth/login` checks the Argon2 hash. Wrong email or wrong password both give the same `401 invalid_credentials`, so the response doesn't reveal which emails exist. On success it sets the session cookie ([ADR-0004](../adr/0004-jwt-in-httponly-cookie.md)).
- **Log out:** `POST /api/auth/logout` clears the cookie and returns `204`; the page goes to `/`.
- **Current user:** `GET /api/auth/me` returns `{id, email}` or `401`. Protected pages call it on load and redirect to `/login.html` on `401`.
- **Session:** a JWT with `sub = user id` and `exp`, in a cookie that is `HttpOnly`, `SameSite=Lax`, `Secure` when `COOKIE_SECURE=true`, with `Max-Age` equal to `JWT_EXPIRE_MINUTES` (default 7 days, so a tester coming back days later is still logged in).
- **Data:** table `users(id, email unique, password_hash, created_at)`.

## Acceptance criteria

- [ ] Registering with a new email logs the user in and shows their (empty) trips page.
- [x] Registering twice with the same email returns `409`.
- [ ] The register form shows a readable message for a taken email.
- [x] A wrong password shows "Wrong email or password." and returns `401`.
- [ ] After log out, opening `/trips.html` redirects to the login page.
- [x] Closing the browser and coming back within 7 days still shows the user's trips without logging in again.
- [x] The `password_hash` column starts with `$argon2`.
- [ ] Forms can be filled and submitted with the keyboard alone, and errors are announced next to the field.

The ticked items are covered by `tests/test_auth.py`. The others need a check in a browser.

## Open questions

- None.
