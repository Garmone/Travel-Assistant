# ADR-0004: Session as a JWT in an HttpOnly cookie

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

After logging in, the browser must prove who it is on every API call, including the streaming one. The brief grades security (hashing, ownership, secrets). The front-end is served from the same origin as the API ([ADR-0003](0003-vanilla-frontend-served-by-fastapi.md)).

## Decision

On login, the API signs a JWT (`sub` = user id, `exp`) with `JWT_SECRET` and sets it in a cookie that is `HttpOnly`, `SameSite=Lax`, and `Secure` in production. A `get_current_user` dependency reads and verifies it on protected routes. Logout clears the cookie. Passwords are hashed with Argon2 through pwdlib.

## Alternatives considered

- **JWT as a Bearer token kept in `localStorage`:** common in FastAPI tutorials and works with the `/docs` *Authorize* button, but any injected script can read the token and send it elsewhere.
- **Server-side sessions table:** allows real revocation on logout, but adds a fourth table, a lookup on every request, and cleanup of expired rows.
- **bcrypt:** also accepted by the brief, but it truncates passwords at 72 bytes and Argon2 is the current recommendation.

## Consequences

- JavaScript cannot read the token, which limits the damage of an XSS bug.
- The browser sends the cookie automatically, so `fetch()` calls need no auth code and the streaming request is authenticated like any other.
- `SameSite=Lax` plus JSON-only endpoints blocks cross-site form posts; we don't need CSRF tokens.
- Logout removes the cookie but doesn't revoke the token; a copied token stays valid until `exp`. Acceptable at this scale.
- Testing protected routes in `/docs` needs the cookie set by calling `/api/auth/login` there first.
