from __future__ import annotations

import logging

import httpx

from enterprise_rag.config import Settings

logger = logging.getLogger(__name__)


def ollama_available(settings: Settings) -> bool:
    try:
        r = httpx.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=3.0)
        return r.status_code == 200
    except Exception:
        return False


def ollama_generate(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
) -> str | None:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
        "options": {"temperature": temperature},
    }
    try:
        r = httpx.post(url, json=payload, timeout=180.0)
        r.raise_for_status()
        data = r.json()
        return (data.get("message") or {}).get("content", "").strip() or None
    except Exception as exc:
        logger.warning("Ollama generation failed: %s", exc)
        return None


def openai_generate(settings: Settings, system: str, user: str) -> str | None:
    if not settings.openai_api_key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        response = client.chat.completions.create(
            model=settings.openai_model,
            temperature=0.1,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (response.choices[0].message.content or "").strip() or None
    except Exception as exc:
        logger.warning("OpenAI generation failed: %s", exc)
        return None


def generate_with_fallback(
    settings: Settings,
    system: str,
    user: str,
) -> tuple[str | None, str]:
    """Returns (text, provider_used). provider_used is 'none' if all failed."""
    provider = settings.llm_provider

    if provider == "template":
        return None, "template"

    if provider in ("auto", "ollama"):
        if ollama_available(settings):
            text = ollama_generate(settings, system, user)
            if text:
                return text, "ollama"

    if provider in ("auto", "openai"):
        text = openai_generate(settings, system, user)
        if text:
            return text, "openai"

    return None, "template"
