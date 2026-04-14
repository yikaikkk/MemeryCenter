from __future__ import annotations

from datetime import datetime, timezone


class ImportanceScorer:
    def score(self, *, confidence: float, frequency: int, last_seen_at: datetime) -> float:
        if last_seen_at.tzinfo is None:
            last_seen_at = last_seen_at.replace(tzinfo=timezone.utc)
        hours = max((datetime.now(timezone.utc) - last_seen_at).total_seconds(), 0.0) / 3600.0
        recency_factor = 1.0 / (1.0 + (hours / 48.0))
        frequency_factor = min(1.0, frequency / 10.0)
        base = 0.45 * confidence + 0.35 * frequency_factor + 0.20 * recency_factor
        return max(0.05, min(base, 1.0))

