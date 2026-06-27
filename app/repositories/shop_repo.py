from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.shop import ShopModel, PurchaseLog


class ShopRepository:
    def __init__(self):
        self.shop_collection = None
        self.purchase_logs_collection = None

    async def _get_shop_collection(self):
        if self.shop_collection is None:
            db = Database.get_db()
            self.shop_collection = db["shop"]
        return self.shop_collection

    async def _get_purchase_logs_collection(self):
        if self.purchase_logs_collection is None:
            db = Database.get_db()
            self.purchase_logs_collection = db["purchase_logs"]
        return self.purchase_logs_collection

    async def get_shop(self, shop_id: str = "main") -> Optional[ShopModel]:
        col = await self._get_shop_collection()
        data = await col.find_one({"shop_id": shop_id})
        return ShopModel(**data) if data else None

    async def create_shop(self, shop: ShopModel) -> bool:
        col = await self._get_shop_collection()
        result = await col.insert_one(shop.model_dump())
        return result.acknowledged

    async def update_shop(self, shop_id: str, data: dict) -> bool:
        col = await self._get_shop_collection()
        result = await col.update_one({"shop_id": shop_id}, {"$set": data})
        return result.modified_count > 0

    async def log_purchase(self, purchase: PurchaseLog) -> bool:
        col = await self._get_purchase_logs_collection()
        result = await col.insert_one(purchase.model_dump())
        return result.acknowledged

    async def refresh_shop(self, shop_id: str, items: list) -> bool:
        col = await self._get_shop_collection()
        result = await col.update_one(
            {"shop_id": shop_id},
            {"$set": {"items": items, "last_refresh": None}},
        )
        return result.modified_count > 0
