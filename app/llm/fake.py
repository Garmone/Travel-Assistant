"""A model that needs no server: tests, CI and offline development use it."""

import asyncio
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, timedelta

from app.llm.base import ChatStream, LLMFailed, Prompt, Usage

WORDS_PER_CHUNK = 3


def day_heading(number: int, day: date) -> str:
    return f"Day {number} — {day:%a} {day.day} {day:%b}"


def canned_itinerary(prompt: Prompt) -> str:
    days = []
    for number in range(1, prompt.days + 1):
        day = prompt.start_date + timedelta(days=number - 1)
        days.append(
            f"{day_heading(number, day)}\n"
            "Morning: Walk around the old town and stop for coffee in a square.\n"
            "Afternoon: Visit the main museum, then rest in a park.\n"
            "Evening: Dinner at a local restaurant near the river.\n"
        )
    tips = "Tips:\n- Buy a transport pass on the first day.\n- Book popular museums ahead.\n"
    return "\n".join(days) + "\n" + tips


def split_into_chunks(text: str) -> list[str]:
    """A few words per chunk, keeping the spaces and newlines, like a real model's stream."""
    words = re.findall(r"\S+\s*", text)
    return ["".join(words[i : i + WORDS_PER_CHUNK]) for i in range(0, len(words), WORDS_PER_CHUNK)]


def count_words(prompt: Prompt) -> int:
    return sum(len(message["content"].split()) for message in prompt.messages)


@dataclass
class FakeStream(ChatStream):
    chunks: list[str] | None = None
    delay: float = 0.0

    async def __aiter__(self) -> AsyncIterator[str]:
        for chunk in self.chunks or []:
            await asyncio.sleep(self.delay)
            yield chunk


@dataclass
class FakeClient:
    """Streams a fixed itinerary for the trip's dates, a few words at a time."""

    delay: float = 0.02

    async def open_stream(self, prompt: Prompt) -> ChatStream:
        chunks = split_into_chunks(canned_itinerary(prompt))
        # Word counts stand in for token counts; there is no tokenizer here.
        usage = Usage(
            input_tokens=count_words(prompt), output_tokens=sum(len(c.split()) for c in chunks)
        )
        return FakeStream(model="fake", usage=usage, chunks=chunks, delay=self.delay)


@dataclass
class FailingFakeStream(FakeStream):
    async def __aiter__(self) -> AsyncIterator[str]:
        for chunk in (self.chunks or [])[:3]:
            yield chunk
        raise LLMFailed("The fake model stopped halfway.")


@dataclass
class FailingFakeClient:
    """Streams a few chunks and then fails, for testing failures mid-stream."""

    async def open_stream(self, prompt: Prompt) -> ChatStream:
        chunks = split_into_chunks(canned_itinerary(prompt))
        return FailingFakeStream(model="fake", chunks=chunks)
