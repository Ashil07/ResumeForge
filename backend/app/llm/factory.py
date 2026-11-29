"""The single entry point for LLM calls (docs/02-architecture.md, "get_llm(task)").

Provider is chosen by LLM_PROVIDER (auto|gemini|mistral|openrouter|none). "auto"
picks the first provider that has an API key. Returns None when no LLM is
configured, and callers must then use their rule-based fallback.
"""

from functools import lru_cache
from typing import Literal

from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import get_settings

Task = Literal["extract", "write", "validate"]


def configured_provider() -> str | None:
    s = get_settings()
    if s.llm_provider == "none":
        return None
    available = {
        "gemini": s.gemini_api_key,
        "mistral": s.mistral_api_key,
        "openrouter": s.openrouter_api_key,
    }
    if s.llm_provider == "auto":
        return next((p for p, key in available.items() if key), None)
    if s.llm_provider in available:
        return s.llm_provider if available[s.llm_provider] else None
    raise ValueError(f"Unknown LLM_PROVIDER {s.llm_provider!r}")


@lru_cache
def get_llm(task: Task = "extract") -> BaseChatModel | None:
    """Chat model for a task, or None. Extraction runs at temperature 0."""
    s = get_settings()
    provider = configured_provider()
    temperature = 0.0 if task in ("extract", "validate") else 0.4
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=s.gemini_model,
            google_api_key=s.gemini_api_key,
            temperature=temperature,
            timeout=s.llm_timeout_s,
            max_retries=1,
        )
    if provider == "mistral":
        from langchain_mistralai import ChatMistralAI

        return ChatMistralAI(
            model=s.mistral_model,
            api_key=s.mistral_api_key,
            temperature=temperature,
            timeout=int(s.llm_timeout_s),
            max_retries=1,
        )
    if provider == "openrouter":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=s.openrouter_model,
            api_key=s.openrouter_api_key,
            base_url="https://openrouter.ai/api/v1",
            temperature=temperature,
            timeout=s.llm_timeout_s,
            max_retries=1,
        )
    return None
