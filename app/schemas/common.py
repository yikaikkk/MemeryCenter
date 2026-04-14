from __future__ import annotations

from pydantic import BaseModel, Field


class Scope(BaseModel):
    tenant_id: str = Field(..., description="Tenant UUID")
    user_id: str = Field(..., description="User UUID")
    task_id: str | None = Field(default=None, description="Task UUID for task memory")
    layer: str = Field(default="global", pattern="^(global|task)$")

