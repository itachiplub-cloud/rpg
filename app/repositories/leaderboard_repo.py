from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.season import LeaderboardEntry


class LeaderboardRepository:
    def __init__(self):
        self.collection = None

    async def _get_collection(self):
        if self.collection is None:
            db = Database.get_db()
            self.collection = db["leaderboards"]
        return self.collection

    async def update_entry(self, entry: LeaderboardEntry) -> bool:
        col = await self._get_collection()
        result = await col.update_one(
            {"user_id": entry.user_id, "season_id": entry.season_id, "category": entry.category},
            {"$set": entry.model_dump()},
            upsert=True,
        )
        return result.acknowledged

    async def get_top(self, category: str, season_id: str, limit: int = 10) -> list[LeaderboardEntry]:
        col = await self._get_collection()
        cursor = col.find({"category": category, "season_id": season_id}).sort("score", -1).limit(limit)
        entries = [LeaderboardEntry(**d) async for d in cursor]
        for i, entry in enumerate(entries):
            entry.rank = i + 1
        return entries

    async def get_user_rank(self, user_id: int, category: str, season_id: str) -> Optional[LeaderboardEntry]:
        col = await self._get_collection()
        data = await col.find_one({"user_id": user_id, "category": category, "season_id": season_id})
        if not data:
            return None
        entry = LeaderboardEntry(**data)
        higher = await col.count_documents({
            "category": category, "season_id": season_id, "score": {"$gt": entry.score}
        })
        entry.rank = higher + 1
        return entry

    async def reset_season_leaderboards(self, season_id: str) -> bool:
        col = await self._get_collection()
        result = await col.delete_many({"season_id": season_id})
        return result.acknowledged

    async def get_all_categories(self, season_id: str) -> list[str]:
        col = await self._get_collection()
        return await col.distinct("category", {"season_id": season_id})
