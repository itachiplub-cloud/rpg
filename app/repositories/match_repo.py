from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.match import MatchModel, BattleLogModel


class MatchRepository:
    def __init__(self):
        self.matches_collection = None
        self.battle_logs_collection = None

    async def _get_matches_collection(self):
        if self.matches_collection is None:
            db = Database.get_db()
            self.matches_collection = db["matches"]
        return self.matches_collection

    async def _get_battle_logs_collection(self):
        if self.battle_logs_collection is None:
            db = Database.get_db()
            self.battle_logs_collection = db["battle_logs"]
        return self.battle_logs_collection

    async def create_match(self, match: MatchModel) -> bool:
        col = await self._get_matches_collection()
        result = await col.insert_one(match.model_dump())
        return result.acknowledged

    async def get_match(self, match_id: str) -> Optional[MatchModel]:
        col = await self._get_matches_collection()
        data = await col.find_one({"match_id": match_id})
        return MatchModel(**data) if data else None

    async def update_match(self, match_id: str, data: dict) -> bool:
        col = await self._get_matches_collection()
        result = await col.update_one({"match_id": match_id}, {"$set": data})
        return result.modified_count > 0

    async def get_active_matches(self) -> list[MatchModel]:
        col = await self._get_matches_collection()
        cursor = col.find({"status": {"$nin": ["completed", "cancelled", "timeout"]}})
        return [MatchModel(**d) async for d in cursor]

    async def get_user_match_history(self, user_id: int, limit: int = 10) -> list[MatchModel]:
        col = await self._get_matches_collection()
        cursor = col.find({"players": user_id}).sort("created_at", -1).limit(limit)
        return [MatchModel(**d) async for d in cursor]

    async def create_battle_log(self, log: BattleLogModel) -> bool:
        col = await self._get_battle_logs_collection()
        result = await col.insert_one(log.model_dump())
        return result.acknowledged

    async def get_battle_log(self, match_id: str) -> Optional[BattleLogModel]:
        col = await self._get_battle_logs_collection()
        data = await col.find_one({"match_id": match_id})
        return BattleLogModel(**data) if data else None

    async def get_recent_matches(self, limit: int = 20) -> list[MatchModel]:
        col = await self._get_matches_collection()
        cursor = col.find({"status": "completed"}).sort("completed_at", -1).limit(limit)
        return [MatchModel(**d) async for d in cursor]
