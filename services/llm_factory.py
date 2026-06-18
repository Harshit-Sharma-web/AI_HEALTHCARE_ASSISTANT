"""LLM factory for CrewAI providers."""

from __future__ import annotations

import os

from crewai import LLM

from config import settings


def _litellm_model(provider: str, model: str) -> str:
    model = model.strip()
    if model.startswith(f"{provider}/"):
        return model
    return f"{provider}/{model}"


def get_crew_llm(provider_override: str | None = None) -> LLM:
    provider = (provider_override or settings.llm_provider).strip().lower()
    if provider == "ollama":
        return LLM(
            model=_litellm_model("ollama", settings.ollama_model),
            base_url=settings.ollama_base_url,
            temperature=0.2,
        )

    if provider != "groq":
        raise RuntimeError(
            f"Unsupported LLM provider={provider!r}. Use 'groq' or 'ollama'."
        )

    key = settings.groq_api_key or os.getenv("GROQ_API_KEY", "")
    if not key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Copy .env.example to .env and add your Groq API key, "
            "or set LLM_PROVIDER=ollama for local Ollama."
        )
    return LLM(
        model=_litellm_model("groq", settings.groq_model),
        api_key=key,
        temperature=0.2,
    )
