from __future__ import annotations

from app.services.container import (
    get_behavior_modeler,
    get_decay_engine,
    get_importance_scorer,
    get_memory_agent,
    get_memory_compressor,
)
from app.services.memory_service import MemoryService
from app.services.task_service import TaskService


def get_memory_service() -> MemoryService:
    return MemoryService(
        agent=get_memory_agent(),
        compressor=get_memory_compressor(),
        decay_engine=get_decay_engine(),
        scorer=get_importance_scorer(),
        behavior_modeler=get_behavior_modeler(),
    )


def get_task_service() -> TaskService:
    return TaskService()

