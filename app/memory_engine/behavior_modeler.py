from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.llm_client import SmallLLMClient
from app.models.entities import MemoryPattern, MemoryProfile, MemoryType


class BehaviorModeler:
    def __init__(self, llm: SmallLLMClient) -> None:
        self.llm = llm

    async def build_user_traits(self, session: AsyncSession, tenant_id: str, user_id: str) -> list[str]:
        rows = (
            await session.execute(
                select(MemoryPattern)
                .where(MemoryPattern.tenant_id == tenant_id, MemoryPattern.user_id == user_id)
                .order_by(MemoryPattern.importance_score.desc())
                .limit(30)
            )
        ).scalars().all()
        if not rows:
            return []

        prompt = (
            "Given behavior patterns, infer stable user traits. "
            "Return JSON {traits:[\"...\"]} with short phrases.\nPatterns:\n- "
            + "\n- ".join(r.summary for r in rows)
        )
        data = await self.llm.chat_json("You infer behavior traits.", prompt)
        traits = data.get("traits", []) if isinstance(data, dict) else []
        clean_traits = [str(t).strip() for t in traits if str(t).strip()]

        for t in clean_traits[:10]:
            key = t.lower().replace(" ", "_")
            existing = (
                await session.execute(
                    select(MemoryProfile).where(
                        MemoryProfile.tenant_id == tenant_id,
                        MemoryProfile.user_id == user_id,
                        MemoryProfile.trait_key == key,
                    )
                )
            ).scalar_one_or_none()
            if existing:
                existing.strength = min(1.0, existing.strength + 0.05)
                existing.importance_score = min(1.0, existing.importance_score + 0.03)
            else:
                session.add(
                    MemoryProfile(
                        tenant_id=tenant_id,
                        user_id=user_id,
                        layer="global",
                        trait_key=key,
                        summary=t,
                        confidence=0.75,
                        strength=0.7,
                        importance_score=0.9,
                    )
                )
        await session.commit()
        return clean_traits

