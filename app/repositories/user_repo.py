from datetime import datetime
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.user import UserModel, UserStats


class UserRepository:
    def __init__(self):
        self.collection = None

    async def _get_collection(self):
        if self.collection is None:
            db = Database.get_db()
            self.collection = db["users"]
        return self.collection

    async def get(self, user_id: int) -> Optional[UserModel]:
        col = await self._get_collection()
        data = await col.find_one({"user_id": user_id})
        return UserModel(**data) if data else None

    async def create(self, user_id: int, username: str = "", first_name: str = "", last_name: str = "") -> UserModel:
        col = await self._get_collection()
        user = UserModel(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        await col.insert_one(user.model_dump())
        return user

    async def update(self, user_id: int, data: dict) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"user_id": user_id}, {"$set": data})
        return result.modified_count > 0

    async def upsert(self, user_id: int, data: dict) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"user_id": user_id}, {"$set": data}, upsert=True)
        return result.acknowledged

    async def update_stats(self, user_id: int, stats: UserStats) -> bool:
        return await self.update(user_id, {"stats": stats.model_dump()})

    async def add_xp(self, user_id: int, amount: int) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"user_id": user_id}, {"$inc": {"xp": amount}})
        return result.modified_count > 0

    async def add_orbs(self, user_id: int, amount: int) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"user_id": user_id}, {"$inc": {"orbs": amount}})
        return result.modified_count > 0

    async def remove_orbs(self, user_id: int, amount: int) -> bool:
        col = await self._get_collection()
        result = await col.update_one(
            {"user_id": user_id, "orbs": {"$gte": amount}},
            {"$inc": {"orbs": -amount}},
        )
        return result.modified_count > 0

    async def add_gems(self, user_id: int, amount: int) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"user_id": user_id}, {"$inc": {"gems": amount}})
        return result.modified_count > 0

    async def get_top(self, category: str, limit: int = 10) -> list[UserModel]:
        col = await self._get_collection()
        sort_map = {
            "level": ("level", -1),
            "wins": ("wins", -1),
            "orbs": ("orbs", -1),
            "mmr": ("mmr", -1),
            "power": ("stats.attack", -1),
            "boss_damage": ("total_boss_damage", -1),
            "dungeon_clears": ("dungeon_clears", -1),
        }
        sort_field = sort_map.get(category, ("level", -1))
        cursor = col.find().sort(*sort_field).limit(limit)
        return [UserModel(**d) async for d in cursor]

    async def get_or_create(self, user_id: int, username: str = "", first_name: str = "", last_name: str = "") -> UserModel:
        user = await self.get(user_id)
        if user:
            if username and username != user.username:
                await self.update(user_id, {"username": username, "last_active": datetime.utcnow()})
            return user
        return await self.create(user_id, username, first_name, last_name)

    async def increment_stat(self, user_id: int, stat: str, amount: int = 1) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"user_id": user_id}, {"$inc": {stat: amount}})
        return result.modified_count > 0

    async def update_after_battle(self, user_id: int, updates: dict) -> bool:
        col = await self._get_collection()
        inc_fields = {k: v for k, v in updates.items() if isinstance(v, int)}
        set_fields = {k: v for k, v in updates.items() if not isinstance(v, int)}
        ops = {}
        if inc_fields:
            ops["$inc"] = inc_fields
        if set_fields:
            ops["$set"] = set_fields
        if ops:
            result = await col.update_one({"user_id": user_id}, ops)
            return result.modified_count > 0
        return False

    async def get_all_users(self) -> list[UserModel]:
        col = await self._get_collection()
        cursor = col.find()
        return [UserModel(**d) async for d in cursor]

    async def count_users(self) -> int:
        col = await self._get_collection()
        return await col.count_documents({})
