from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

from app.integrations.embedding_client import EmbeddingClient
from app.integrations.llm_client import SmallLLMClient
from app.models.entities import MemoryEvent, MemoryPattern


@dataclass(slots=True)
class EventCluster:
    event_ids: list[str]
    summaries: list[str]
    memory_type: str
    centroid: list[float]


class MemoryCompressor:
    def __init__(self, embedder: EmbeddingClient, llm: SmallLLMClient) -> None:
        self.embedder = embedder
        self.llm = llm

    async def cluster_events(self, events: list[MemoryEvent], threshold: float = 0.82) -> list[EventCluster]:
        vectors = [await self.embedder.embed(e.summary) for e in events]
        clusters: list[list[int]] = []
        for i, v in enumerate(vectors):
            placed = False
            for c in clusters:
                centroid = self._centroid([vectors[j] for j in c])
                if self._cosine(v, centroid) >= threshold:
                    c.append(i)
                    placed = True
                    break
            if not placed:
                clusters.append([i])

        output: list[EventCluster] = []
        for idxs in clusters:
            if len(idxs) < 2:
                continue
            cluster_events = [events[i] for i in idxs]
            by_type: dict[str, int] = defaultdict(int)
            for e in cluster_events:
                by_type[e.memory_type.value] += 1
            dominant_type = sorted(by_type.items(), key=lambda x: x[1], reverse=True)[0][0]
            output.append(
                EventCluster(
                    event_ids=[e.id for e in cluster_events],
                    summaries=[e.summary for e in cluster_events],
                    memory_type=dominant_type,
                    centroid=self._centroid([vectors[i] for i in idxs]),
                )
            )
        return output

    async def generate_patterns(self, clusters: list[EventCluster]) -> list[dict]:
        patterns: list[dict] = []
        for c in clusters:
            prompt = (
                "Create one high-level behavior pattern from these repeated events. "
                "Return one concise sentence.\nEvents:\n- " + "\n- ".join(c.summaries[:10])
            )
            summary = await self.llm.chat_text("You compress repeated behavior into patterns.", prompt, max_tokens=80)
            if not summary:
                summary = c.summaries[0]
            patterns.append(
                {
                    "summary": summary.strip(),
                    "memory_type": c.memory_type,
                    "source_event_count": len(c.event_ids),
                    "confidence": min(0.95, 0.65 + (len(c.event_ids) / 20)),
                    "embedding": c.centroid,
                }
            )
        return patterns

    async def promote_to_profile(self, patterns: list[MemoryPattern], threshold: float = 0.75) -> list[dict]:
        candidates = [p for p in patterns if p.importance_score >= threshold and p.source_event_count >= 3]
        if not candidates:
            return []
        prompt = (
            "Generate stable user traits from behavior patterns. Return JSON {traits:[{trait_key,summary,confidence}]}. "
            "Patterns:\n- "
            + "\n- ".join(p.summary for p in candidates[:12])
        )
        data = await self.llm.chat_json("Infer long-term user profile traits.", prompt)
        traits = data.get("traits", []) if isinstance(data, dict) else []
        out = []
        for t in traits:
            if not isinstance(t, dict):
                continue
            trait_key = str(t.get("trait_key", "")).strip().lower().replace(" ", "_")
            summary = str(t.get("summary", "")).strip()
            confidence = float(t.get("confidence", 0.7))
            if not trait_key or not summary:
                continue
            out.append({"trait_key": trait_key, "summary": summary, "confidence": max(0.0, min(confidence, 1.0))})
        return out

    def _centroid(self, vectors: list[list[float]]) -> list[float]:
        if not vectors:
            return []
        dim = len(vectors[0])
        c = [0.0] * dim
        for v in vectors:
            for i in range(dim):
                c[i] += v[i]
        n = float(len(vectors))
        return [x / n for x in c]

    def _cosine(self, a: list[float], b: list[float]) -> float:
        if not a or not b:
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a)) or 1.0
        nb = math.sqrt(sum(y * y for y in b)) or 1.0
        return dot / (na * nb)

