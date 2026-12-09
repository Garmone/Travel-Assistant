---
paths:
  - "static/**"
---

# Front-end conventions

- Plain HTML, CSS and ES modules. No framework, no build step, no CDN scripts.
- All API calls go through `api()` in `static/js/api.js`, which sends JSON and throws an `ApiError` with the server's `code`, `message` and `fields`. Protected pages start with `await requireUser()`, which redirects to `/login.html` on `401`.
- Put user data and model output in the page with `textContent`, never `innerHTML`.
- Keyboard: every action is a real `<button>` or `<a>`, forms use `<label for>`, focus is visible, and after an error focus moves to the message or the first invalid field.
- Streaming output region: `aria-live="polite"` status line, `aria-busy` on the output while generating, button disabled until the stream ends.
- Error messages come from the API's `message` field; don't invent different wording in the page.
