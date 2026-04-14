from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.postgres import vector_store
from app.memory_engine.agent import MemoryAgent
from app.memory_engine.behavior_modeler import BehaviorModeler
from app.memory_engine.compressor import MemoryCompressor
from app.memory_engine.decay import DecayEngine
from app.memory_engine.scorer import ImportanceScorer
from app.memory_engine.types import RankedMemory
from app.models.entities import MemoryEvent, MemoryPattern, MemoryProfile, MemoryType


class MemoryService:
    def __init__(
        self,
        *,
        agent: MemoryAgent,
        compressor: MemoryCompressor,
        decay_engine: DecayEngine,
        scorer: ImportanceScorer,
        behavior_modeler: BehaviorModeler,
    ) -> None:
        self.settings = get_settings()
        self.agent = agent
        self.compressor = compressor
        self.decay_engine = decay_engine
        self.scorer = scorer
        self.behavior_modeler = behavior_modeler

    async def write_memory(
        self,
        session: AsyncSession,
        *,
        tenant_id: str,
        user_id: str,
        task_id: str | None,
        layer: str,
        text: str,
    ) -> dict[str, Any]:
        extracted = await self.agent.extract(text)
        persisted_events: list[MemoryEvent] = []
        for mem in extracted:
            emb = await self.compressor.embedder.embed(mem.summary)
            dedup_hits = await vector_store.similar_memories(
                tenant_id=UUID(tenant_id),
                user_id=UUID(user_id),
                task_id=UUID(task_id) if task_id else None,
                layer=layer,
                memory_level="event",
                embedding=emb,
                limit=1,
            )
            existing: MemoryEvent | None = None
            if dedup_hits and dedup_hits[0].similarity >= self.settings.event_dedup_threshold:
                existing = (
                    await session.execute(select(MemoryEvent).where(MemoryEvent.id == str(dedup_hits[0].memory_id)))
                ).scalar_one_or_none()

            if existing:
                existing.raw_text = mem.content
                existing.summary = mem.summary
                existing.confidence = max(existing.confidence, mem.confidence)
                existing.frequency += 1
                existing.last_seen_at = datetime.now(timezone.utc)
                existing.importance_score = self.scorer.score(
                    confidence=existing.confidence,
                    frequency=existing.frequency,
                    last_seen_at=existing.last_seen_at,
                )
                target_event = existing
            else:
                target_event = MemoryEvent(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    task_id=task_id,
                    layer=layer,
                    raw_text=mem.content,
                    summary=mem.summary,
                    memory_type=MemoryType(mem.memory_type),
                    confidence=mem.confidence,
                    importance_score=self.scorer.score(
                        confidence=mem.confidence,
                        frequency=1,
                        last_seen_at=datetime.now(timezone.utc),
                    ),
                )
                session.add(target_event)
                await session.flush()

            await vector_store.upsert_embedding(
                memory_id=UUID(target_event.id),
                tenant_id=UUID(tenant_id),
                user_id=UUID(user_id),
                task_id=UUID(task_id) if task_id else None,
                layer=layer,
                memory_level="event",
                embedding=emb,
            )
            persisted_events.append(target_event)

        await session.commit()
        generated = await self._compress_and_promote(session, tenant_id=tenant_id, user_id=user_id, task_id=task_id, layer=layer)
        return {
            "events": persisted_events,
            "patterns_generated": generated["patterns"],
            "profiles_generated": generated["profiles"],
        }

    async def query_memory(
        self,
        session: AsyncSession,
        *,
        tenant_id: str,
        user_id: str,
        task_id: str | None,
        query: str,
        top_k: int,
    ) -> list[RankedMemory]:
        emb = await self.compressor.embedder.embed(query)
        rows = await vector_store.query_across_levels(
            tenant_id=UUID(tenant_id),
            user_id=UUID(user_id),
            task_id=UUID(task_id) if task_id else None,
            embedding=emb,
            limit_per_level=top_k,
        )
        ranked: list[RankedMemory] = []
        for row in rows:
            memory_id = str(row["memory_id"])
            level = str(row["memory_level"])
            similarity = float(row["similarity"])
            layer = str(row["layer"])
            entity = await self._load_memory_by_level(session, level=level, memory_id=memory_id)
            if not entity:
                continue
            decay = self.decay_engine.compute_decay(entity.last_seen_at, level)
            final = similarity * float(entity.importance_score) * decay
            ranked.append(
                RankedMemory(
                    memory_id=memory_id,
                    level=level,
                    layer=layer,
                    summary=entity.summary,
                    memory_type=str(entity.memory_type.value if hasattr(entity, "memory_type") else "trait"),
                    similarity=similarity,
                    importance_score=float(entity.importance_score),
                    decay_score=decay,
                    final_score=final,
                    last_seen_at=entity.last_seen_at,
                )
            )
        ranked.sort(key=lambda x: x.final_score, reverse=True)
        return ranked[:top_k]

    async def refresh_behavior_traits(self, session: AsyncSession, *, tenant_id: str, user_id: str) -> list[str]:
        return await self.behavior_modeler.build_user_traits(session, tenant_id, user_id)

    async def _compress_and_promote(
        self, session: AsyncSession, *, tenant_id: str, user_id: str, task_id: str | None, layer: str
    ) -> dict[str, int]:
        events = (
            await session.execute(
                select(MemoryEvent)
                .where(
                    MemoryEvent.tenant_id == tenant_id,
                    MemoryEvent.user_id == user_id,
                    MemoryEvent.layer == layer,
                    MemoryEvent.task_id == task_id,
                )
                .order_by(MemoryEvent.last_seen_at.desc())
                .limit(120)
            )
        ).scalars().all()
        clusters = await self.compressor.cluster_events(events)
        generated_patterns = await self.compressor.generate_patterns(clusters)

        pattern_count = 0
        for p in generated_patterns:
            existing = await self._dedup_pattern(
                session,
                tenant_id=tenant_id,
                user_id=user_id,
                task_id=task_id,
                layer=layer,
                embedding=p["embedding"],
            )
            if existing:
                existing.summary = p["summary"]
                existing.source_event_count += p["source_event_count"]
                existing.confidence = max(existing.confidence, p["confidence"])
                existing.last_seen_at = datetime.now(timezone.utc)
                existing.importance_score = self.scorer.score(
                    confidence=existing.confidence,
                    frequency=existing.source_event_count,
                    last_seen_at=existing.last_seen_at,
                )
                pattern = existing
            else:
                pattern = MemoryPattern(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    task_id=task_id,
                    layer=layer,
                    summary=p["summary"],
                    memory_type=MemoryType(p["memory_type"]),
                    source_event_count=p["source_event_count"],
                    confidence=p["confidence"],
                    importance_score=self.scorer.score(
                        confidence=p["confidence"],
                        frequency=p["source_event_count"],
                        last_seen_at=datetime.now(timezone.utc),
                    ),
                )
                session.add(pattern)
                await session.flush()
            pattern_count += 1
            await vector_store.upsert_embedding(
                memory_id=UUID(pattern.id),
                tenant_id=UUID(tenant_id),
                user_id=UUID(user_id),
                task_id=UUID(task_id) if task_id else None,
                layer=layer,
                memory_level="pattern",
                embedding=p["embedding"],
            )

        await session.commit()
        patterns = (
            await session.execute(
                select(MemoryPattern).where(MemoryPattern.tenant_id == tenant_id, MemoryPattern.user_id == user_id)
            )
        ).scalars().all()
        traits = await self.compressor.promote_to_profile(patterns, self.settings.profile_promotion_threshold)
        profile_count = 0
        for t in traits:
            existing = (
                await session.execute(
                    select(MemoryProfile).where(
                        MemoryProfile.tenant_id == tenant_id,
                        MemoryProfile.user_id == user_id,
                        MemoryProfile.trait_key == t["trait_key"],
                    )
                )
            ).scalar_one_or_none()
            if existing:
                existing.summary = t["summary"]
                existing.confidence = max(existing.confidence, t["confidence"])
                existing.strength = min(1.0, existing.strength + 0.06)
                existing.last_seen_at = datetime.now(timezone.utc)
                existing.importance_score = min(1.0, existing.importance_score + 0.03)
                profile = existing
            else:
                profile = MemoryProfile(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    layer="global",
                    trait_key=t["trait_key"],
                    summary=t["summary"],
                    confidence=t["confidence"],
                    strength=0.72,
                    importance_score=0.9,
                )
                session.add(profile)
                await session.flush()
            profile_count += 1
            vec = await self.compressor.embedder.embed(profile.summary)
            await vector_store.upsert_embedding(
                memory_id=UUID(profile.id),
                tenant_id=UUID(tenant_id),
                user_id=UUID(user_id),
                task_id=None,
                layer="global",
                memory_level="profile",
                embedding=vec,
            )
        await session.commit()
        return {"patterns": pattern_count, "profiles": profile_count}

    async def _dedup_pattern(
        self,
        session: AsyncSession,
        *,
        tenant_id: str,
        user_id: str,
        task_id: str | None,
        layer: str,
        embedding: list[float],
    ) -> MemoryPattern | None:
        hits = await vector_store.similar_memories(
            tenant_id=UUID(tenant_id),
            user_id=UUID(user_id),
            task_id=UUID(task_id) if task_id else None,
            layer=layer,
            memory_level="pattern",
            embedding=embedding,
            limit=1,
        )
        if not hits or hits[0].similarity < self.settings.pattern_dedup_threshold:
            return None
        return (
            await session.execute(select(MemoryPattern).where(MemoryPattern.id == str(hits[0].memory_id)))
        ).scalar_one_or_none()

    async def _load_memory_by_level(self, session: AsyncSession, *, level: str, memory_id: str) -> Any:
        if level == "event":
            return (await session.execute(select(MemoryEvent).where(MemoryEvent.id == memory_id))).scalar_one_or_none()
        if level == "pattern":
            return (await session.execute(select(MemoryPattern).where(MemoryPattern.id == memory_id))).scalar_one_or_none()
        if level == "profile":
            return (await session.execute(select(MemoryProfile).where(MemoryProfile.id == memory_id))).scalar_one_or_none()
        return None

