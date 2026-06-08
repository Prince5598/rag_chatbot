"""Groq API client for Llama models. Free tier available."""

import os
from typing import AsyncIterator, List, Optional
from groq import AsyncGroq

from app.config import settings
from app.models import Citation

# Lazy init: don't create client at import time
_groq: Optional[AsyncGroq] = None

CITATION_PATTERN = os.environ.get("CITATION_PATTERN", r"\[Video\s+([AB])\s*-\s*Chunk\s+(\d+)\]")


def _get_groq() -> AsyncGroq:
    global _groq
    if _groq is None:
        _groq = AsyncGroq(api_key=settings.groq_api_key)
    return _groq


async def stream_chat(
    system_prompt: str,
    user_message: str,
    history: Optional[List[dict]] = None,
) -> AsyncIterator[str]:
    """Stream tokens from Groq Llama model."""
    client = _get_groq()
    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    stream = await client.chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        temperature=settings.groq_temperature,
        max_tokens=settings.groq_max_tokens,
        stream=True,
        stop=None,
    )

    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


async def chat_complete(
    system_prompt: str,
    user_message: str,
    history: Optional[List[dict]] = None,
) -> str:
    """Non-streaming completion for internal reasoning."""
    client = _get_groq()
    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    response = await client.chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        temperature=settings.groq_temperature,
        max_tokens=settings.groq_max_tokens,
        stream=False,
    )

    return response.choices[0].message.content