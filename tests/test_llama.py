"""LlamaClient against a fake llama-server: httpx.MockTransport answers instead of the model."""

import asyncio
import json
from datetime import date

import httpx
import pytest

from app.llm import get_llm_client
from app.llm.base import LLMFailed, LLMUnavailable, Prompt
from app.llm.llama import LlamaClient
from app.main import app
from tests.conftest import create_trip

PROMPT = Prompt(
    messages=[{"role": "user", "content": "Plan this trip."}],
    start_date=date(2027, 3, 12),
    end_date=date(2027, 3, 15),
)


def sse_body(*chunks: dict | str) -> bytes:
    lines = [f"data: {c if isinstance(c, str) else json.dumps(c)}\n\n" for c in chunks]
    return "".join(lines).encode()


def text_chunk(text: str) -> dict:
    return {"model": "gemma-4-e4b", "choices": [{"index": 0, "delta": {"content": text}}]}


FINAL_CHUNK = {
    "model": "gemma-4-e4b",
    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 210, "completion_tokens": 3},
}


def llama_answering(handler) -> LlamaClient:
    return LlamaClient(url="http://llama.test", transport=httpx.MockTransport(handler))


def answer(status: int, body: bytes) -> LlamaClient:
    return llama_answering(lambda request: httpx.Response(status, content=body))


async def collect(client: LlamaClient):
    stream = await client.open_stream(PROMPT)
    texts = [text async for text in stream]
    return texts, stream


def run(client: LlamaClient):
    return asyncio.run(collect(client))


def test_streams_the_text_and_reads_model_and_usage():
    body = sse_body(text_chunk("Day 1"), text_chunk(" — Fri"), FINAL_CHUNK, "[DONE]")

    texts, stream = run(answer(200, body))

    assert texts == ["Day 1", " — Fri"]
    assert stream.model == "gemma-4-e4b"
    assert (stream.usage.input_tokens, stream.usage.output_tokens) == (210, 3)


def test_falls_back_to_timings_when_there_is_no_usage():
    final = {
        "choices": [{"delta": {}, "finish_reason": "stop"}],
        "timings": {"prompt_n": 50, "predicted_n": 1},
    }

    _, stream = run(answer(200, sse_body(text_chunk("Hi"), final, "[DONE]")))

    assert (stream.usage.input_tokens, stream.usage.output_tokens) == (50, 1)


def test_sends_the_messages_with_thinking_off_and_a_token_limit_for_the_days():
    sent = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent["path"] = request.url.path
        sent["body"] = json.loads(request.content)
        return httpx.Response(200, content=sse_body(text_chunk("Hi"), "[DONE]"))

    run(llama_answering(handler))

    assert sent["path"] == "/v1/chat/completions"
    assert sent["body"]["messages"] == PROMPT.messages
    assert sent["body"]["stream"] is True
    assert sent["body"]["chat_template_kwargs"] == {"enable_thinking": False}
    assert sent["body"]["max_tokens"] == 150 * 4 + 300


def test_server_not_running_is_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    with pytest.raises(LLMUnavailable):
        run(llama_answering(handler))


def test_model_still_loading_is_unavailable():
    body = b'{"error": {"code": 503, "message": "Loading model"}}'

    with pytest.raises(LLMUnavailable):
        run(answer(503, body))


def test_other_error_status_is_a_failure():
    with pytest.raises(LLMFailed, match="500"):
        run(answer(500, b'{"error": {"message": "boom"}}'))


def test_error_inside_the_stream_is_a_failure():
    body = sse_body(text_chunk("Day 1"), {"error": {"message": "context full"}})

    with pytest.raises(LLMFailed, match="context full"):
        run(answer(200, body))


def test_read_timeout_mid_stream_is_a_failure():
    class StallingStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield sse_body(text_chunk("Day 1"))
            raise httpx.ReadTimeout("no chunk for 60 s")

    client = llama_answering(lambda request: httpx.Response(200, stream=StallingStream()))

    async def first_text_then_rest():
        stream = await client.open_stream(PROMPT)
        texts = []
        with pytest.raises(LLMFailed):
            async for text in stream:
                texts.append(text)
        return texts

    assert asyncio.run(first_text_then_rest()) == ["Day 1"]


def test_route_saves_what_llama_server_streamed(ana):
    trip = create_trip(ana)
    body = sse_body(text_chunk("Day 1 — Fri 12 Mar\n"), text_chunk("Morning: Alfama."), FINAL_CHUNK)
    app.dependency_overrides[get_llm_client] = lambda: answer(200, body + b"data: [DONE]\n\n")

    response = ana.post(f"/api/trips/{trip['id']}/itineraries", json={"instructions": ""})

    assert response.status_code == 200
    saved = ana.get(f"/api/trips/{trip['id']}/itineraries").json()
    assert saved[0]["content"] == "Day 1 — Fri 12 Mar\nMorning: Alfama."
    assert saved[0]["model"] == "gemma-4-e4b"
