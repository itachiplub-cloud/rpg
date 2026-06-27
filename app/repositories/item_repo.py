from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import Database
from app.models.item import ItemModel, InventoryItem, WeaponModel
from app.models.enums import Rarity


class ItemRepository:
    def __init__(self):
        self.items_collection = None
        self.inventory_collection = None
        self.weapons_collection = None

    async def _get_items_collection(self):
        if self.items_collection is None:
            db = Database.get_db()
            self.items_collection = db["items"]
        return self.items_collection

    async def _get_inventory_collection(self):
        if self.inventory_collection is None:
            db = Database.get_db()
            self.inventory_collection = db["inventory"]
        return self.inventory_collection

    async def _get_weapons_collection(self):
        if self.weapons_collection is None:
            db = Database.get_db()
            self.weapons_collection = db["weapons"]
        return self.weapons_collection

    async def get_item(self, item_id: str) -> Optional[ItemModel]:
        col = await self._get_items_collection()
        data = await col.find_one({"item_id": item_id})
        return ItemModel(**data) if data else None

    async def get_all_items(self) -> list[ItemModel]:
        col = await self._get_items_collection()
        cursor = col.find()
        return [ItemModel(**d) async for d in cursor]

    async def get_items_by_rarity(self, rarity: Rarity) -> list[ItemModel]:
        col = await self._get_items_collection()
        cursor = col.find({"rarity": rarity.value if hasattr(rarity, "value") else rarity})
        return [ItemModel(**d) async for d in cursor]

    async def create_item(self, item: ItemModel) -> bool:
        col = await self._get_items_collection()
        result = await col.insert_one(item.model_dump())
        return result.acknowledged

    async def get_inventory(self, user_id: int) -> list[InventoryItem]:
        col = await self._get_inventory_collection()
        cursor = col.find({"user_id": user_id})
        return [InventoryItem(**d) async for d in cursor]

    async def add_to_inventory(self, user_id: int, item_id: str, quantity: int = 1) -> bool:
        col = await self._get_inventory_collection()
        item = await self.get_item(item_id)
        if item and item.stackable:
            existing = await col.find_one({"user_id": user_id, "item_id": item_id})
            if existing:
                result = await col.update_one(
                    {"user_id": user_id, "item_id": item_id},
                    {"$inc": {"quantity": quantity}},
                )
                return result.modified_count > 0
        result = await col.insert_one(InventoryItem(user_id=user_id, item_id=item_id, quantity=quantity).model_dump())
        return result.acknowledged

    async def remove_from_inventory(self, user_id: int, item_id: str, quantity: int = 1) -> bool:
        col = await self._get_inventory_collection()
        existing = await col.find_one({"user_id": user_id, "item_id": item_id})
        if not existing:
            return False
        if existing["quantity"] > quantity:
            result = await col.update_one(
                {"user_id": user_id, "item_id": item_id},
                {"$inc": {"quantity": -quantity}},
            )
            return result.modified_count > 0
        elif existing["quantity"] == quantity:
            result = await col.delete_one({"user_id": user_id, "item_id": item_id})
            return result.deleted_count > 0
        return False

    async def get_weapon(self, weapon_id: str) -> Optional[WeaponModel]:
        col = await self._get_weapons_collection()
        data = await col.find_one({"weapon_id": weapon_id})
        return WeaponModel(**data) if data else None

    async def get_user_weapons(self, user_id: int) -> list[WeaponModel]:
        col = await self._get_weapons_collection()
        cursor = col.find({"owner_id": user_id})
        return [WeaponModel(**d) async for d in cursor]

    async def create_weapon(self, weapon: WeaponModel) -> bool:
        col = await self._get_weapons_collection()
        result = await col.insert_one(weapon.model_dump())
        return result.acknowledged

    async def update_weapon(self, weapon_id: str, data: dict) -> bool:
        col = await self._get_weapons_collection()
        result = await col.update_one({"weapon_id": weapon_id}, {"$set": data})
        return result.modified_count > 0

    async def equip_weapon(self, user_id: int, weapon_id: str) -> bool:
        weapons = await self.get_user_weapons(user_id)
        for w in weapons:
            if w.equipped:
                await self.update_weapon(w.weapon_id, {"equipped": False})
        return await self.update_weapon(weapon_id, {"equipped": True})

    async def unequip_weapon(self, user_id: int, weapon_id: str) -> bool:
        return await self.update_weapon(weapon_id, {"equipped": False})

    async def get_equipped_weapon(self, user_id: int) -> Optional[WeaponModel]:
        col = await self._get_weapons_collection()
        data = await col.find_one({"owner_id": user_id, "equipped": True})
        return WeaponModel(**data) if data else None

    async def has_item(self, user_id: int, item_id: str) -> bool:
        col = await self._get_inventory_collection()
        existing = await col.find_one({"user_id": user_id, "item_id": item_id})
        return existing is not None

    async def get_item_count(self, user_id: int, item_id: str) -> int:
        col = await self._get_inventory_collection()
        existing = await col.find_one({"user_id": user_id, "item_id": item_id})
        return existing["quantity"] if existing else 0
