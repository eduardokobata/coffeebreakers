import logging
import os

from app.config import get_settings
from app.llm.base import LLMProvider, LLMUnavailable
from app.llm.mock import MockProvider

log = logging.getLogger("app.llm")
_override: LLMProvider | None = None
_cached: LLMProvider | None = None

__all__ = ["LLMProvider", "LLMUnavailable", "get_provider", "set_provider"]


def _has_credentials() -> bool:
    s = get_settings()
    return bool(s.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


def _gemini_key() -> str:
    return get_settings().gemini_api_key or os.environ.get("GOOGLE_API_KEY", "")


def get_provider() -> LLMProvider:
    """LLM_PROVIDER=mock (padrão, sem rede e sem custo), anthropic ou gemini (precisam de credencial)."""
    global _cached
    if _override is not None:
        return _override
    if _cached is not None:
        return _cached
    s = get_settings()
    if s.llm_provider == "anthropic":
        if _has_credentials():
            from app.llm.anthropic_provider import AnthropicProvider

            _cached = AnthropicProvider(api_key=s.anthropic_api_key or None, model=s.llm_model or None)
            return _cached
        log.warning("LLM_PROVIDER=anthropic sem ANTHROPIC_API_KEY: usando o provedor mock.")
    elif s.llm_provider == "gemini":
        if _gemini_key():
            from app.llm.gemini_provider import GeminiProvider

            fallbacks = tuple(m.strip() for m in s.gemini_fallback_models.split(",") if m.strip())
            _cached = GeminiProvider(api_key=_gemini_key(), model=s.llm_model or None, fallback_models=fallbacks,
                                     timeout=s.llm_timeout_seconds, tutor_timeout=s.tutor_timeout_seconds)
            return _cached
        log.warning("LLM_PROVIDER=gemini sem GEMINI_API_KEY: usando o provedor mock.")
    elif s.llm_provider != "mock":
        log.warning("Provedor de LLM desconhecido %r: usando o provedor mock.", s.llm_provider)
    _cached = MockProvider()
    return _cached


def set_provider(provider: LLMProvider | None) -> None:
    """Troca o provedor (testes)."""
    global _override, _cached
    _override = provider
    _cached = None
