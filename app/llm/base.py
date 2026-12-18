"""The interface every model client follows, so routers never depend on one provider."""

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import date
from typing import Protocol


class LLMError(Exception):
    """Base class for model failures the route turns into a clear message."""


class LLMUnavailable(LLMError):
    """The model server isn't running or is still loading."""


class LLMFailed(LLMError):
    """The model server answered with an error, or stopped answering."""


@dataclass
class Prompt:
    messages: list[dict[str, str]]
    start_date: date
    end_date: date

    @property
    def days(self) -> int:
        return (self.end_date - self.start_date).days + 1


@dataclass
class Usage:
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass
class ChatStream:
    """The model's answer as an async iterator of text chunks.

    Subclasses write `__aiter__` as an async generator and fill in `usage` when it ends.
    """

    model: str
    usage: Usage = field(default_factory=Usage)

    def __aiter__(self) -> AsyncIterator[str]:
        raise NotImplementedError


class LLMClient(Protocol):
    async def open_stream(self, prompt: Prompt) -> ChatStream:
        """Start a generation. Raises an LLMError if the provider refuses it before any text."""
        ...
