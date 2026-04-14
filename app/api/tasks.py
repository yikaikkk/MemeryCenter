from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_task_service
from app.core.security import verify_aksk
from app.db.mysql import get_mysql_session
from app.schemas.task import TaskCreateRequest, TaskCreateResponse
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskCreateResponse, dependencies=[Depends(verify_aksk)])
async def create_task(
    payload: TaskCreateRequest,
    session: AsyncSession = Depends(get_mysql_session),
    task_service: TaskService = Depends(get_task_service),
) -> TaskCreateResponse:
    task = await task_service.create_task(
        session,
        tenant_id=payload.tenant_id,
        user_id=payload.user_id,
        title=payload.title,
        status=payload.status,
    )
    return TaskCreateResponse(
        id=task.id,
        tenant_id=task.tenant_id,
        user_id=task.user_id,
        title=task.title,
        status=task.status,
        created_at=task.created_at,
    )

