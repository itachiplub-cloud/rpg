from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.boss import BossModel, DungeonModel


class BossRepository:
    def __init__(self):
        self.bosses_collection = None
        self.dungeons_collection = None

    async def _get_bosses_collection(self):
        if self.bosses_collection is None:
            db = Database.get_db()
            self.bosses_collection = db["bosses"]
        return self.bosses_collection

    async def _get_dungeons_collection(self):
        if self.dungeons_collection is None:
            db = Database.get_db()
            self.dungeons_collection = db["dungeons"]
        return self.dungeons_collection

    async def get_boss(self, boss_id: str) -> Optional[BossModel]:
        col = await self._get_bosses_collection()
        data = await col.find_one({"boss_id": boss_id})
        return BossModel(**data) if data else None

    async def get_all_bosses(self) -> list[BossModel]:
        col = await self._get_bosses_collection()
        cursor = col.find()
        return [BossModel(**d) async for d in cursor]

    async def create_boss(self, boss: BossModel) -> bool:
        col = await self._get_bosses_collection()
        result = await col.insert_one(boss.model_dump())
        return result.acknowledged

    async def update_boss(self, boss_id: str, data: dict) -> bool:
        col = await self._get_bosses_collection()
        result = await col.update_one({"boss_id": boss_id}, {"$set": data})
        return result.modified_count > 0

    async def defeat_boss(self, boss_id: str, user_id: int) -> bool:
        col = await self._get_bosses_collection()
        result = await col.update_one(
            {"boss_id": boss_id},
            {"$set": {"is_alive": False, "defeated_by": user_id, "defeated_at": None}},
        )
        return result.modified_count > 0

    async def respawn_boss(self, boss_id: str) -> bool:
        col = await self._get_bosses_collection()
        result = await col.update_one(
            {"boss_id": boss_id},
            {"$set": {"is_alive": True, "defeated_by": None, "defeated_at": None}, "$inc": {"spawn_count": 1}},
        )
        return result.modified_count > 0

    async def get_dungeon(self, dungeon_id: str) -> Optional[DungeonModel]:
        col = await self._get_dungeons_collection()
        data = await col.find_one({"dungeon_id": dungeon_id})
        return DungeonModel(**data) if data else None

    async def get_all_dungeons(self) -> list[DungeonModel]:
        col = await self._get_dungeons_collection()
        cursor = col.find()
        return [DungeonModel(**d) async for d in cursor]

    async def create_dungeon(self, dungeon: DungeonModel) -> bool:
        col = await self._get_dungeons_collection()
        result = await col.insert_one(dungeon.model_dump())
        return result.acknowledged

    async def update_dungeon(self, dungeon_id: str, data: dict) -> bool:
        col = await self._get_dungeons_collection()
        result = await col.update_one({"dungeon_id": dungeon_id}, {"$set": data})
        return result.modified_count > 0
