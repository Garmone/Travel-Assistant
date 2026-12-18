"""Model clients. Routers get one through `get_llm_client` and never call a provider directly."""

from app.config import get_settings
from app.llm.base import LLMClient
from app.llm.fake import FakeClient
from app.llm.llama import LlamaClient


def get_llm_client() -> LLMClient:
    settings = get_settings()
    if settings.llm_provider == "llama":
        return LlamaClient(url=settings.llm_url)
    return FakeClient()
