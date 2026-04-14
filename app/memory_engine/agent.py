from __future__ import annotations

from typing import Any

from app.integrations.llm_client import SmallLLMClient
from app.memory_engine.types import ExtractedMemory

ALLOWED_TYPES = {"preference", "fact", "event", "intent"}


class MemoryAgent:
    def __init__(self, llm: SmallLLMClient) -> None:
        self.llm = llm

    async def extract(self, text: str) -> list[ExtractedMemory]:
        system = (
            "Extract reusable user memories from text. Return JSON with key 'memories', each memory with "
            "type(preference|fact|event|intent), content, summary, confidence(0..1). Keep summaries concise."
        )
        data = await self.llm.chat_json(system, text)
        memories = self._parse_memories(data)
        if memories:
            return memories
        summary = await self.summarize(text)
        mem_type = await self.classify(text)
        return [ExtractedMemory(memory_type=mem_type, content=text, summary=summary, confidence=0.55)]

    async def summarize(self, text: str) -> str:
        system = "Summarize as one short, reusable memory sentence."
        out = await self.llm.chat_text(system, text, max_tokens=80)
        return out.strip() or text[:180]

    async def classify(self, text: str) -> str:
        system = "Classify memory type using only one label: preference, fact, event, or intent."
        out = (await self.llm.chat_text(system, text, max_tokens=5)).lower().strip()
        return out if out in ALLOWED_TYPES else self._heuristic_type(text)

    def _parse_memories(self, payload: dict[str, Any]) -> list[ExtractedMemory]:
        rows = payload.get("memories")
        if not isinstance(rows, list):
            return []
        output: list[ExtractedMemory] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            m_type = str(row.get("type", "")).lower()
            content = str(row.get("content", "")).strip()
            summary = str(row.get("summary", "")).strip()
            confidence = float(row.get("confidence", 0.5))
            if not content:
                continue
            if m_type not in ALLOWED_TYPES:
                m_type = self._heuristic_type(content)
            if not summary:
                summary = content[:180]
            output.append(
                ExtractedMemory(
                    memory_type=m_type,
                    content=content,
                    summary=summary,
                    confidence=max(0.0, min(confidence, 1.0)),
                )
            )
        return output

    def _heuristic_type(self, text: str) -> str:
        t = text.lower()
        if any(x in t for x in ("prefer", "usually", "like", "hate")):
            return "preference"
        if any(x in t for x in ("will", "plan", "want to", "intend")):
            return "intent"
        if any(x in t for x in ("today", "yesterday", "happened", "met", "did")):
            return "event"
        return "fact"

