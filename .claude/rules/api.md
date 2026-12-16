---
paths:
  - "app/**"
  - "tests/**"
---

# API conventions

- Routes live under `/api`, one router per resource in `app/routers/`.
- Request and response bodies are Pydantic models in `app/schemas.py`; never return ORM objects or `password_hash`.
- Every error goes through `app/errors.py` and has the shape `{"error": {"code": "snake_case_code", "message": "Sentence for the user."}}`. That includes `422` validation errors and `HTTPException`s.
- Status codes: `201` on create, `204` on delete and logout, `401` not logged in, `404` missing or not owned, `409` conflict, `422` invalid input, `429` model busy (no free generation slot), `502`/`503` model failure.
- Ownership: load trips with `select(Trip).where(Trip.id == trip_id, Trip.user_id == user.id)`. Itineraries are reached through their trip. Never fetch by id alone and check afterwards.
- Model calls only through `app/llm`; map `LLMError` subclasses to the codes above.
- Every new route gets a test, including the "other user gets 404" case for owned resources.
