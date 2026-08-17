"""LiteLLM helper: Perplexity, OpenAI, Anthropic, or local Ollama."""

from __future__ import annotations

import os


def get_model() -> str:
    model = os.getenv("LITELLM_MODEL", "perplexity/sonar").strip()
    if model in {"sonar", "sonar-pro", "sonar-reasoning", "sonar-reasoning-pro"}:
        return f"perplexity/{model}"
    return model


def _model_lower() -> str:
    return get_model().lower()


def is_ollama() -> bool:
    model = _model_lower()
    return model.startswith("ollama/") or model.startswith("ollama_chat/")


def is_perplexity() -> bool:
    model = _model_lower()
    return model.startswith("perplexity/") or "perplexity" in model or model.startswith("pplx/")


def _perplexity_key() -> str:
    return (
        os.getenv("PERPLEXITY_API_KEY", "").strip()
        or os.getenv("PERPLEXITYAI_API_KEY", "").strip()
    )


def is_ai_available() -> bool:
    """True when the configured provider can be called."""
    model = _model_lower()
    if is_ollama():
        return True
    if is_perplexity():
        return bool(_perplexity_key())
    if "claude" in model or "anthropic" in model:
        return bool(os.getenv("ANTHROPIC_API_KEY", "").strip())
    if "gpt" in model or "openai" in model:
        return bool(os.getenv("OPENAI_API_KEY", "").strip())
    return bool(
        _perplexity_key()
        or os.getenv("OPENAI_API_KEY", "").strip()
        or os.getenv("ANTHROPIC_API_KEY", "").strip()
    )


def complete(messages: list[dict], temperature: float = 0.2, max_tokens: int = 500) -> str:
    """Run a LiteLLM chat completion and return the assistant text."""
    import litellm

    kwargs: dict = {
        "model": get_model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if is_ollama():
        kwargs["api_base"] = os.getenv("OLLAMA_API_BASE", "http://localhost:11434").strip()
    if is_perplexity() and _perplexity_key():
        kwargs["api_key"] = _perplexity_key()
    response = litellm.completion(**kwargs)
    return (response.choices[0].message.content or "").strip()
