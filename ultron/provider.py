from __future__ import annotations

import json
import os
import urllib.request
from typing import Any


class ProviderError(RuntimeError):
    pass


def complete(prompt: str, *, timeout: int = 60) -> str:
    api_key = os.getenv("ULTRON_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ProviderError(
            "No AI provider configured. Set ULTRON_API_KEY (or OPENAI_API_KEY)."
        )

    endpoint = os.getenv(
        "ULTRON_API_BASE",
        "https://api.openai.com/v1/chat/completions",
    )
    model = os.getenv("ULTRON_MODEL", "gpt-4o-mini")
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Ultron, a careful AI coding and security agent. "
                    "Give actionable answers, cite repository paths, and never invent "
                    "files or changes."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "ultron-agent/0.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise ProviderError(f"AI provider request failed: {exc}") from exc

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("AI provider returned an unexpected response") from exc
