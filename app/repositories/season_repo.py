from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.season import SeasonModel


class SeasonRepository:
    def __init__(self):
        self.collection = None

    async def _get_collection(self):
        if self.collection is None:
            db = Database.get_db()
            self.collection = db["seasons"]
        return self.collection

    async def get_active_season(self) -> Optional[SeasonModel]:
        col = await self._get_collection()
        data = await col.find_one({"status": "active"})
        return SeasonModel(**data) if data else None

    async def get_season(self, season_id: str) -> Optional[SeasonModel]:
        col = await self._get_collection()
        data = await col.find_one({"season_id": season_id})
        return SeasonModel(**data) if data else None

    async def create_season(self, season: SeasonModel) -> bool:
        col = await self._get_collection()
        result = await col.insert_one(season.model_dump())
        return result.acknowledged

    async def update_season(self, season_id: str, data: dict) -> bool:
        col = await self._get_collection()
        result = await col.update_one({"season_id": season_id}, {"$set": data})
        return result.modified_count > 0

    async def end_active_season(self) -> Optional[SeasonModel]:
        col = await self._get_collection()
        season = await self.get_active_season()
        if season:
            await self.update_season(season.season_id, {"status": "ended"})
        return season

    async def get_all_seasons(self) -> list[SeasonModel]:
        col = await self._get_collection()
        cursor = col.find().sort("number", -1)
        return [SeasonModel(**d) async for d in cursor]

    async def get_previous_season(self) -> Optional[SeasonModel]:
        col = await self._get_collection()
        data = await col.find_one({"status": "ended"}, sort=[("end_date", -1)])
        return SeasonModel(**data) if data else None
