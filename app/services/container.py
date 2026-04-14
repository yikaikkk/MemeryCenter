from __future__ import annotations

from functools import lru_cache

from app.integrations.embedding_client import EmbeddingClient
from app.integrations.llm_client import SmallLLMClient
from app.memory_engine.agent import MemoryAgent
from app.memory_engine.behavior_modeler import BehaviorModeler
from app.memory_engine.compressor import MemoryCompressor
from app.memory_engine.decay import DecayEngine
from app.memory_engine.scorer import ImportanceScorer


@lru_cache(maxsize=1)
def get_llm_client() -> SmallLLMClient:
    return SmallLLMClient()


@lru_cache(maxsize=1)
def get_embedding_client() -> EmbeddingClient:
    return EmbeddingClient()


@lru_cache(maxsize=1)
def get_memory_agent() -> MemoryAgent:
    return MemoryAgent(get_llm_client())


@lru_cache(maxsize=1)
def get_memory_compressor() -> MemoryCompressor:
    return MemoryCompressor(get_embedding_client(), get_llm_client())


@lru_cache(maxsize=1)
def get_decay_engine() -> DecayEngine:
    return DecayEngine()


@lru_cache(maxsize=1)
def get_importance_scorer() -> ImportanceScorer:
    return ImportanceScorer()


@lru_cache(maxsize=1)
def get_behavior_modeler() -> BehaviorModeler:
    return BehaviorModeler(get_llm_client())

