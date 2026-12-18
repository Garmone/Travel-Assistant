"""Generating, listing and deleting a trip's itineraries. Streaming design:
docs/design/itinerary-streaming.md."""

import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool
from starlette.types import Receive, Scope, Send

from app.db import DbSession, get_session_factory
from app.errors import ApiError
from app.llm import get_llm_client
from app.llm.base import ChatStream, LLMClient, LLMError, LLMFailed, LLMUnavailable, Prompt
from app.llm.prompts import build_prompt
from app.llm.slots import generation_slots
from app.models import Itinerary, Trip, User
from app.routers.trips import get_owned_trip
from app.schemas import ItineraryCreate, ItineraryOut
from app.security import CurrentUser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/trips/{trip_id}/itineraries", tags=["itineraries"])

LlmClient = Annotated[LLMClient, Depends(get_llm_client)]
SessionFactory = Annotated[sessionmaker[Session], Depends(get_session_factory)]

BUSY = "The AI service is busy right now. Try again in a minute."
UNAVAILABLE = "The AI service is not available right now."
FAILED = "The AI service failed to respond. Try again."


def sse(event: str, data: dict) -> str:
    """One Server-Sent Event. The data is JSON so newlines in the text don't break framing."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


class SlotStreamingResponse(StreamingResponse):
    """Holds a generation slot for exactly as long as the response is being sent, and gives
    it back however the response ends: finished, failed or the browser went away."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            generation_slots.release()


def load_prompt(db: Session, user: User, trip_id: int, instructions: str) -> Prompt:
    trip = get_owned_trip(db, user, trip_id)
    prompt = build_prompt(trip, instructions)
    # Give the connection back now: the stream can last a minute and doesn't need it.
    db.close()
    return prompt


async def open_stream(llm: LLMClient, prompt: Prompt) -> ChatStream:
    try:
        return await llm.open_stream(prompt)
    except LLMUnavailable as error:
        raise ApiError(503, "llm_unavailable", UNAVAILABLE) from error
    except LLMFailed as error:
        raise ApiError(502, "llm_failed", FAILED) from error


def save_itinerary(make_session: sessionmaker[Session], itinerary: Itinerary) -> int:
    with make_session() as db:
        db.add(itinerary)
        db.commit()
        return itinerary.id


async def stream_events(
    stream: ChatStream,
    make_session: sessionmaker[Session],
    trip_id: int,
    instructions: str,
    started: float,
) -> AsyncIterator[str]:
    """Token events, then exactly one `done` or `error`. Saves only if the model finished."""
    parts = []
    try:
        async for text in stream:
            parts.append(text)
            yield sse("token", {"text": text})
        content = "".join(parts)
        if not content.strip():
            raise LLMFailed("The model returned no text.")

        latency_ms = round((time.perf_counter() - started) * 1000)
        itinerary = Itinerary(
            trip_id=trip_id,
            content=content,
            instructions=instructions,
            model=stream.model,
            latency_ms=latency_ms,
            input_tokens=stream.usage.input_tokens,
            output_tokens=stream.usage.output_tokens,
        )
        itinerary_id = await run_in_threadpool(save_itinerary, make_session, itinerary)
        yield sse("done", {"itinerary_id": itinerary_id, "latency_ms": latency_ms})
    except LLMError:
        logger.exception("Model failed while generating for trip %s", trip_id)
        yield sse("error", {"code": "llm_failed", "message": FAILED})
    except Exception:
        logger.exception("Generation failed for trip %s", trip_id)
        yield sse(
            "error", {"code": "internal_error", "message": "Something went wrong on our side."}
        )


@router.get("", response_model=list[ItineraryOut])
def list_itineraries(trip_id: int, user: CurrentUser, db: DbSession) -> list[Itinerary]:
    """The trip's itineraries, newest first."""
    get_owned_trip(db, user, trip_id)
    query = select(Itinerary).where(Itinerary.trip_id == trip_id).order_by(Itinerary.id.desc())
    return list(db.scalars(query))


@router.post(
    "",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}, "description": "Server-Sent Events"}},
)
async def generate_itinerary(
    trip_id: int,
    body: ItineraryCreate,
    user: CurrentUser,
    db: DbSession,
    llm: LlmClient,
    make_session: SessionFactory,
) -> StreamingResponse:
    """**Calls the model.** Streams `token` events, then `done` (saved) or `error` (not saved)."""
    # The database calls are blocking, so they run in a thread and don't hold up other streams.
    prompt = await run_in_threadpool(load_prompt, db, user, trip_id, body.instructions)

    if not generation_slots.try_acquire():
        raise ApiError(429, "llm_busy", BUSY)
    try:
        started = time.perf_counter()
        stream = await open_stream(llm, prompt)
        events = stream_events(stream, make_session, trip_id, body.instructions, started)
        return SlotStreamingResponse(
            events,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    except BaseException:
        # No response will be sent, so the response can't give the slot back.
        generation_slots.release()
        raise


@router.delete("/{itinerary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_itinerary(trip_id: int, itinerary_id: int, user: CurrentUser, db: DbSession) -> None:
    query = (
        select(Itinerary)
        .join(Trip)
        .where(Itinerary.id == itinerary_id, Itinerary.trip_id == trip_id, Trip.user_id == user.id)
    )
    itinerary = db.scalar(query)
    if itinerary is None:
        raise ApiError(404, "itinerary_not_found", "Itinerary not found.")
    db.delete(itinerary)
    db.commit()
