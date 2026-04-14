from __future__ import annotations

import math
from datetime import datetime, timezone

from app.core.config import get_settings


class DecayEngine:
    def __init__(self) -> None:
        self.settings = get_settings()

    def compute_decay(self, last_seen_at: datetime, memory_level: str, now: datetime | None = None) -> float:
        now = now or datetime.now(timezone.utc)
        if last_seen_at.tzinfo is None:
            last_seen_at = last_seen_at.replace(tzinfo=timezone.utc)
        hours = max((now - last_seen_at).total_seconds(), 0.0) / 3600.0
        if memory_level == "profile":
            lam = self.settings.profile_decay_lambda
        elif memory_level == "pattern":
            lam = self.settings.pattern_decay_lambda
        elif memory_level == "event":
            lam = self.settings.event_decay_lambda
        else:
            lam = self.settings.default_decay_lambda
        return math.exp(-lam * hours)

