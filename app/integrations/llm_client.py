from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import get_settings


class SmallLLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._timeout = httpx.Timeout(20.0, connect=3.0)

    async def chat_json(self, system: str, user: str) -> dict[str, Any]:
        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                r = await client.post(self.settings.llm_api_url, json=payload)
                r.raise_for_status()
                text = r.json()["choices"][0]["message"]["content"]
                return json.loads(text)
        except Exception:
            return {}

    async def chat_text(self, system: str, user: str, max_tokens: int = 256) -> str:
        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                r = await client.post(self.settings.llm_api_url, json=payload)
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            return ""

