from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TaskCreateRequest(BaseModel):
    tenant_id: str
    user_id: str
    title: str = Field(..., min_length=1, max_length=255)
    status: str = Field(default="active", max_length=32)


class TaskCreateResponse(BaseModel):
    id: str
    tenant_id: str
    user_id: str
    title: str
    status: str
    created_at: datetime

