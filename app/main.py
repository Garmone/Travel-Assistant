from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.errors import register_error_handlers
from app.routers import auth, itineraries, trips

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Travel Assistant API",
        description="Save trips and generate day-by-day itineraries with a language model.",
        version="0.1.0",
    )
    register_error_handlers(app)
    app.include_router(auth.router)
    app.include_router(trips.router)
    app.include_router(itineraries.router)

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        """Liveness check for the deploy script. Doesn't touch the database, so Neon can sleep."""
        return {"status": "ok"}

    # Mounted last so it doesn't shadow /api or /docs.
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


app = create_app()
