from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import Scope


class MemoryWriteRequest(Scope):
    text: str = Field(..., min_length=1, max_length=8000)


class MemoryWriteItem(BaseModel):
    memory_id: str
    level: str
    summary: str
    confidence: float


class MemoryWriteResponse(BaseModel):
    events: list[MemoryWriteItem]
    patterns_generated: int
    profiles_generated: int


class MemoryQueryRequest(Scope):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=10, ge=1, le=30)


class MemoryResult(BaseModel):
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


class MemoryQueryResponse(BaseModel):
    results: list[MemoryResult]

