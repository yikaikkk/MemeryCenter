from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import Task


class TaskService:
    async def create_task(self, session: AsyncSession, *, tenant_id: str, user_id: str, title: str, status: str) -> Task:
        task = Task(tenant_id=tenant_id, user_id=user_id, title=title, status=status)
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

