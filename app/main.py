from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.memory import router as memory_router
from app.api.tasks import router as task_router
from app.core.config import get_settings
from app.db.mysql import init_mysql
from app.db.postgres import vector_store


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_mysql()
    await vector_store.connect()
    yield
    await vector_store.close()


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.include_router(memory_router)
app.include_router(task_router)


@app.get("/healthz", tags=["system"])
async def healthz() -> dict[str, str]:
    return {"status": "ok"}

