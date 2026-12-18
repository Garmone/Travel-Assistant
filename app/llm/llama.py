"""Gemma 4 E4B served by llama.cpp's llama-server on our own server (ADR-0010).

llama-server speaks OpenAI's chat completions API. With `stream: true` it answers with
Server-Sent Events: one `data: {json}` line per chunk of text, then `data: [DONE]`.
"""

import json
import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from app.llm.base import ChatStream, LLMFailed, LLMUnavailable, Prompt, Usage

logger = logging.getLogger(__name__)

# A whole itinerary takes 25–45 s, but the gap between two chunks is well under a second.
# The first chunk comes after the prompt is read, which takes a few seconds on our CPU.
TIMEOUT = httpx.Timeout(connect=5, read=60, write=10, pool=5)


def max_tokens(prompt: Prompt) -> int:
    """Room for about 150 tokens a day: the benchmark's plans used 100–130."""
    return 150 * prompt.days + 300


def request_body(prompt: Prompt) -> dict:
    return {
        "messages": prompt.messages,
        "stream": True,
        "stream_options": {"include_usage": True},
        "max_tokens": max_tokens(prompt),
        # Gemma 4 can think before it answers; we want the plan straight away.
        "chat_template_kwargs": {"enable_thinking": False},
    }


def read_usage(chunk: dict) -> Usage | None:
    """Token counts from the last chunks: `usage` (OpenAI's format) or llama.cpp's `timings`."""
    if usage := chunk.get("usage"):
        return Usage(
            input_tokens=usage.get("prompt_tokens"), output_tokens=usage.get("completion_tokens")
        )
    if timings := chunk.get("timings"):
        return Usage(input_tokens=timings.get("prompt_n"), output_tokens=timings.get("predicted_n"))
    return None


@dataclass
class LlamaStream(ChatStream):
    client: httpx.AsyncClient | None = None
    response: httpx.Response | None = None

    async def __aiter__(self) -> AsyncIterator[str]:
        try:
            async for line in self.response.aiter_lines():
                if not line.startswith("data: "):
                    continue  # blank lines between events
                data = line.removeprefix("data: ")
                if data == "[DONE]":
                    return
                for text in self.read_chunk(json.loads(data)):
                    yield text
        except httpx.HTTPError as error:
            raise LLMFailed(f"llama-server stopped answering: {error!r}") from error
        except json.JSONDecodeError as error:
            raise LLMFailed(f"llama-server sent a line that isn't JSON: {error}") from error
        finally:
            await self.response.aclose()
            await self.client.aclose()

    def read_chunk(self, chunk: dict) -> list[str]:
        if "error" in chunk:
            raise LLMFailed(f"llama-server sent an error: {chunk['error']}")
        self.model = chunk.get("model") or self.model
        self.usage = read_usage(chunk) or self.usage
        texts = []
        for choice in chunk.get("choices", []):
            if text := choice.get("delta", {}).get("content"):
                texts.append(text)
            if choice.get("finish_reason") == "length":
                logger.warning("The itinerary reached max_tokens and was cut off.")
        return texts


@dataclass
class LlamaClient:
    url: str
    # Tests pass an httpx.MockTransport here, so they never reach a real llama-server.
    transport: httpx.AsyncBaseTransport | None = None

    async def open_stream(self, prompt: Prompt) -> ChatStream:
        client = httpx.AsyncClient(base_url=self.url, timeout=TIMEOUT, transport=self.transport)
        request = client.build_request("POST", "/v1/chat/completions", json=request_body(prompt))
        try:
            response = await client.send(request, stream=True)
        except (httpx.ConnectError, httpx.ConnectTimeout) as error:
            await client.aclose()
            raise LLMUnavailable(f"Can't reach llama-server at {self.url}: {error!r}") from error
        except httpx.HTTPError as error:
            await client.aclose()
            raise LLMFailed(f"llama-server didn't answer: {error!r}") from error

        if response.status_code != 200:
            body = (await response.aread()).decode(errors="replace")[:500]
            await response.aclose()
            await client.aclose()
            message = f"llama-server answered {response.status_code}: {body}"
            # 503 is what llama-server answers while it is still loading the model.
            if response.status_code == 503:
                raise LLMUnavailable(message)
            raise LLMFailed(message)

        return LlamaStream(model="llama-server", client=client, response=response)
