# ADR-0005: Groq in production, a fake model for tests and offline development

- **Status:** Superseded by [ADR-0010](0010-gemma-on-llama-server.md)
- **Date:** 2026-12-09

## Context

The deployed app needs a hosted model on a free plan: Ollama cannot run on Render's free tier and Gemini's free plan is not available in the EU. Groq's free plan has rate limits. Tests must run in CI without keys or network, and three people developing at once should not burn through the shared quota.

## Decision

Define a small interface in `app/llm/base.py`: an async generator that yields text chunks and, at the end, the token usage. Two implementations: `GroqClient` (the `groq` SDK, streaming chat completion) and `FakeClient` (yields a canned itinerary word by word with a short delay; a variant raises an error for failure tests). `LLM_PROVIDER` picks one at startup.

## Alternatives considered

- **Groq everywhere:** simpler, but tests would need a key and network, CI would need a secret, and development would eat the free quota.
- **Ollama locally, Groq deployed:** a real model offline, but every member must install Ollama and download a model, and it still doesn't help CI.
- **OpenAI-compatible client pointed at Groq:** would make switching providers trivial, but it's one more abstraction nobody asked for; the interface already isolates the provider.

## Consequences

- Tests are fast, free and deterministic, and CI needs no secrets.
- Routers never import the Groq SDK, so swapping providers touches one file.
- The fake model doesn't show real latency or quality; the latency measurements for the report must use Groq.
