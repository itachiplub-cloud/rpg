from datetime import datetime, timedelta
from typing import Optional
from app.core.database import Database


class CooldownService:
    def __init__(self):
        self.redis = None

    async def _get_redis(self):
        if self.redis is None:
            self.redis = Database.get_redis()
        return self.redis

    async def set_cooldown(self, user_id: int, cooldown_type: str, seconds: int) -> bool:
        r = await self._get_redis()
        key = f"cooldown:{user_id}:{cooldown_type}"
        await r.setex(key, seconds, str(datetime.utcnow().timestamp()))
        return True

    async def get_cooldown(self, user_id: int, cooldown_type: str) -> Optional[int]:
        r = await self._get_redis()
        key = f"cooldown:{user_id}:{cooldown_type}"
        ttl = await r.ttl(key)
        return ttl if ttl > 0 else None

    async def is_on_cooldown(self, user_id: int, cooldown_type: str) -> bool:
        remaining = await self.get_cooldown(user_id, cooldown_type)
        return remaining is not None and remaining > 0

    async def get_remaining_seconds(self, user_id: int, cooldown_type: str) -> int:
        remaining = await self.get_cooldown(user_id, cooldown_type)
        return remaining or 0

    async def clear_cooldown(self, user_id: int, cooldown_type: str) -> bool:
        r = await self._get_redis()
        key = f"cooldown:{user_id}:{cooldown_type}"
        await r.delete(key)
        return True

    async def get_all_cooldowns(self, user_id: int) -> dict[str, int]:
        r = await self._get_redis()
        pattern = f"cooldown:{user_id}:*"
        keys = await r.keys(pattern)
        cooldowns = {}
        for key in keys:
            cooldown_type = key.split(":")[-1]
            ttl = await r.ttl(key)
            if ttl > 0:
                cooldowns[cooldown_type] = ttl
        return cooldowns

    async def clear_all_cooldowns(self, user_id: int) -> bool:
        r = await self._get_redis()
        pattern = f"cooldown:{user_id}:*"
        keys = await r.keys(pattern)
        if keys:
            await r.delete(*keys)
        return True
