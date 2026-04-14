from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_memory_service
from app.core.config import get_settings
from app.core.security import verify_aksk
from app.db.mysql import get_mysql_session
from app.schemas.memory import MemoryQueryRequest, MemoryQueryResponse, MemoryResult, MemoryWriteRequest, MemoryWriteResponse
from app.services.memory_service import MemoryService
from app.workers.tasks import build_traits, compress_and_promote

router = APIRouter(prefix="/memory", tags=["memory"])


@router.post("/write", response_model=MemoryWriteResponse, dependencies=[Depends(verify_aksk)])
async def write_memory(
    payload: MemoryWriteRequest,
    session: AsyncSession = Depends(get_mysql_session),
    service: MemoryService = Depends(get_memory_service),
) -> MemoryWriteResponse:
    data = await service.write_memory(
        session,
        tenant_id=payload.tenant_id,
        user_id=payload.user_id,
        task_id=payload.task_id,
        layer=payload.layer,
        text=payload.text,
    )
    settings = get_settings()
    if settings.enable_async_tasks:
        compress_and_promote.delay(payload.tenant_id, payload.user_id, payload.task_id, payload.layer)
        build_traits.delay(payload.tenant_id, payload.user_id)
    events = [
        {"memory_id": e.id, "level": "event", "summary": e.summary, "confidence": e.confidence}
        for e in data["events"]
    ]
    return MemoryWriteResponse(
        events=events,
        patterns_generated=data["patterns_generated"],
        profiles_generated=data["profiles_generated"],
    )


@router.post("/query", response_model=MemoryQueryResponse, dependencies=[Depends(verify_aksk)])
async def query_memory(
    payload: MemoryQueryRequest,
    session: AsyncSession = Depends(get_mysql_session),
    service: MemoryService = Depends(get_memory_service),
) -> MemoryQueryResponse:
    rows = await service.query_memory(
        session,
        tenant_id=payload.tenant_id,
        user_id=payload.user_id,
        task_id=payload.task_id,
        query=payload.query,
        top_k=payload.top_k,
    )
    return MemoryQueryResponse(results=[MemoryResult(**vars(r)) for r in rows])

