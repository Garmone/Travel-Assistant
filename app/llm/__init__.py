"""Model clients. Routers get one through `get_llm_client` and never call a provider directly."""

from app.config import get_settings
from app.llm.base import ChatStream, LLMClient, LLMUnavailable, Prompt
from app.llm.fake import FakeClient


class UnavailableClient:
    """Stands in for a provider that isn't built yet (llama-server, ADR-0010)."""

    async def open_stream(self, prompt: Prompt) -> ChatStream:
        raise LLMUnavailable("No model client is built for this LLM_PROVIDER yet.")


def get_llm_client() -> LLMClient:
    if get_settings().llm_provider == "fake":
        return FakeClient()
    return UnavailableClient()
