from __future__ import annotations

import hashlib
import math

import httpx

from app.core.config import get_settings


class EmbeddingClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._timeout = httpx.Timeout(15.0, connect=3.0)

    async def embed(self, text: str) -> list[float]:
        payload = {"model": self.settings.embedding_model, "input": text}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                r = await client.post(self.settings.embedding_api_url, json=payload)
                r.raise_for_status()
                data = r.json()["data"][0]["embedding"]
                if len(data) >= self.settings.embedding_dim:
                    return [float(x) for x in data[: self.settings.embedding_dim]]
        except Exception:
            pass
        return self._fallback_embedding(text, self.settings.embedding_dim)

    def _fallback_embedding(self, text: str, dim: int) -> list[float]:
        vec = [0.0] * dim
        tokens = text.lower().split()
        if not tokens:
            return vec
        for t in tokens:
            h = hashlib.sha256(t.encode("utf-8")).digest()
            for i in range(min(8, dim)):
                vec[(h[i] + i * 13) % dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

