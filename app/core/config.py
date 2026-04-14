from __future__ import annotations

from functools import lru_cache
from typing import Dict

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Memory Center Enterprise"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    mysql_dsn: str
    postgres_dsn: str
    redis_url: str = "redis://127.0.0.1:6379/0"

    llm_api_url: str
    llm_model: str
    embedding_api_url: str
    embedding_model: str
    embedding_dim: int = 1536

    aksk_pairs: Dict[str, str] = Field(default_factory=dict)
    signature_ttl_seconds: int = 300

    event_dedup_threshold: float = 0.88
    pattern_dedup_threshold: float = 0.84
    profile_promotion_threshold: float = 0.75

    default_decay_lambda: float = 0.003
    profile_decay_lambda: float = 0.0002
    pattern_decay_lambda: float = 0.001
    event_decay_lambda: float = 0.004

    celery_broker_url: str = "redis://127.0.0.1:6379/1"
    celery_result_backend: str = "redis://127.0.0.1:6379/2"
    enable_async_tasks: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

