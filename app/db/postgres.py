from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

import asyncpg
from pgvector.asyncpg import register_vector

from app.core.config import get_settings


@dataclass(slots=True)
class SimilarMemory:
    memory_id: UUID
    similarity: float
    memory_level: str
    layer: str


class PostgresVectorStore:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(dsn=self._settings.postgres_dsn, min_size=1, max_size=10)
        async with self._pool.acquire() as conn:
            await register_vector(conn)
            await self.ensure_schema(conn)

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def ensure_schema(self, conn: asyncpg.Connection) -> None:
        dim = self._settings.embedding_dim
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        await conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS memory_embeddings (
                memory_id UUID PRIMARY KEY,
                tenant_id UUID NOT NULL,
                user_id UUID NOT NULL,
                task_id UUID NULL,
                layer TEXT NOT NULL,
                memory_level TEXT NOT NULL,
                embedding VECTOR({dim}) NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        await conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memory_embeddings_scope
            ON memory_embeddings (tenant_id, user_id, task_id, layer, memory_level)
            """
        )

    async def upsert_embedding(
        self,
        *,
        memory_id: UUID,
        tenant_id: UUID,
        user_id: UUID,
        task_id: UUID | None,
        layer: str,
        memory_level: str,
        embedding: list[float],
    ) -> None:
        assert self._pool is not None, "Postgres pool is not initialized"
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO memory_embeddings (
                    memory_id, tenant_id, user_id, task_id, layer, memory_level, embedding, updated_at
                ) VALUES ($1,$2,$3,$4,$5,$6,$7,NOW())
                ON CONFLICT (memory_id) DO UPDATE SET
                    tenant_id = EXCLUDED.tenant_id,
                    user_id = EXCLUDED.user_id,
                    task_id = EXCLUDED.task_id,
                    layer = EXCLUDED.layer,
                    memory_level = EXCLUDED.memory_level,
                    embedding = EXCLUDED.embedding,
                    updated_at = NOW()
                """,
                memory_id,
                tenant_id,
                user_id,
                task_id,
                layer,
                memory_level,
                embedding,
            )

    async def similar_memories(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        task_id: UUID | None,
        layer: str,
        memory_level: str,
        embedding: list[float],
        limit: int = 8,
    ) -> list[SimilarMemory]:
        assert self._pool is not None, "Postgres pool is not initialized"
        query = """
            SELECT memory_id, 1 - (embedding <=> $1::vector) AS similarity, memory_level, layer
            FROM memory_embeddings
            WHERE tenant_id = $2
              AND user_id = $3
              AND memory_level = $4
              AND layer = $5
              AND (($6::uuid IS NULL AND task_id IS NULL) OR task_id = $6)
            ORDER BY embedding <=> $1::vector
            LIMIT $7
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, embedding, tenant_id, user_id, memory_level, layer, task_id, limit)
        return [
            SimilarMemory(
                memory_id=row["memory_id"],
                similarity=float(row["similarity"]),
                memory_level=row["memory_level"],
                layer=row["layer"],
            )
            for row in rows
        ]

    async def query_across_levels(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        task_id: UUID | None,
        embedding: list[float],
        limit_per_level: int = 10,
    ) -> list[dict[str, Any]]:
        assert self._pool is not None, "Postgres pool is not initialized"
        query = """
            SELECT memory_id, memory_level, layer, 1 - (embedding <=> $1::vector) AS similarity
            FROM memory_embeddings
            WHERE tenant_id = $2
              AND user_id = $3
              AND (
                layer = 'global'
                OR (layer = 'task' AND task_id = $4)
              )
            ORDER BY embedding <=> $1::vector
            LIMIT $5
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, embedding, tenant_id, user_id, task_id, limit_per_level * 3)
        return [dict(row) for row in rows]


vector_store = PostgresVectorStore()

