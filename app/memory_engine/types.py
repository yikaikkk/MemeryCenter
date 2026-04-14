from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class ExtractedMemory:
    memory_type: str
    content: str
    summary: str
    confidence: float


@dataclass(slots=True)
class RankedMemory:
    memory_id: str
    level: str
    layer: str
    summary: str
    memory_type: str
    similarity: float
    importance_score: float
    decay_score: float
    final_score: float
    last_seen_at: datetime

