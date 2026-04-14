from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.db.mysql import session_factory
from app.db.postgres import vector_store
from app.models.entities import MemoryLayer
from app.services.container import (
    get_behavior_modeler,
    get_decay_engine,
    get_importance_scorer,
    get_memory_agent,
    get_memory_compressor,
)
from app.services.memory_service import MemoryService
from app.workers.celery_app import celery_app


def _service() -> MemoryService:
    return MemoryService(
        agent=get_memory_agent(),
        compressor=get_memory_compressor(),
        decay_engine=get_decay_engine(),
        scorer=get_importance_scorer(),
        behavior_modeler=get_behavior_modeler(),
    )


@celery_app.task(name="memory.compress_and_promote")
def compress_and_promote(tenant_id: str, user_id: str, task_id: str | None, layer: str = "global") -> dict:
    async def _run() -> dict:
        await vector_store.connect()
        async with session_factory() as session:
            data = await _service()._compress_and_promote(
                session, tenant_id=tenant_id, user_id=user_id, task_id=task_id, layer=layer
            )
        await vector_store.close()
        return data

    return asyncio.run(_run())


@celery_app.task(name="memory.build_traits")
def build_traits(tenant_id: str, user_id: str) -> list[str]:
    async def _run() -> list[str]:
        await vector_store.connect()
        async with session_factory() as session:
            traits = await _service().refresh_behavior_traits(session, tenant_id=tenant_id, user_id=user_id)
        await vector_store.close()
        return traits

    return asyncio.run(_run())

