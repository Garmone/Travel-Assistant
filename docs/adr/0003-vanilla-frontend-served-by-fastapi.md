# ADR-0003: Plain HTML/CSS/JS front-end served by FastAPI

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

The brief requires our own pages that use our API and work with the keyboard; Streamlit and Gradio are not accepted, and a framework only if we already know one. The pages are few (landing, register, login, trips, trip). Time is short and every member must explain the front-end code.

## Decision

Write the pages in plain HTML, CSS and JavaScript (ES modules, no build step) under `static/`, served by the same FastAPI app. Pages get their data only through `fetch()` calls to `/api/*`.

## Alternatives considered

- **React or Vue:** not known well by the whole group, adds a build step and probably a second deployment, and more code to explain for five pages.
- **Jinja templates rendered on the server:** fewer requests, but the pages would not "use your API", and mixing rendered data with JS-driven streaming gets messy.
- **Separate static host (e.g. GitHub Pages) for the front-end:** a second deployment, plus cross-origin cookies and CORS for no benefit.

## Consequences

- One deployment, one origin: the session cookie works with `SameSite=Lax` and no CORS setup.
- No component library: accessibility (labels, focus order, visible focus, `aria-live` for streaming) is our job and must be checked by hand.
- Shared code (API calls, error display, auth redirect) lives in a small `static/js/api.js` imported by every page.
