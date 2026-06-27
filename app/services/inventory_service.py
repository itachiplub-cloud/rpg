from typing import Optional
from app.repositories.item_repo import ItemRepository
from app.repositories.user_repo import UserRepository


class InventoryService:
    def __init__(self):
        self.item_repo = ItemRepository()
        self.user_repo = UserRepository()

    async def get_inventory(self, user_id: int) -> list[dict]:
        inventory = await self.item_repo.get_inventory(user_id)
        result = []
        for inv_item in inventory:
            item = await self.item_repo.get_item(inv_item.item_id)
            result.append({
                "item": item,
                "quantity": inv_item.quantity,
                "durability": inv_item.durability,
                "is_equipped": inv_item.is_equipped,
            })
        return result

    async def add_item(self, user_id: int, item_id: str, quantity: int = 1) -> bool:
        return await self.item_repo.add_to_inventory(user_id, item_id, quantity)

    async def remove_item(self, user_id: int, item_id: str, quantity: int = 1) -> bool:
        return await self.item_repo.remove_from_inventory(user_id, item_id, quantity)

    async def has_item(self, user_id: int, item_id: str) -> bool:
        return await self.item_repo.has_item(user_id, item_id)

    async def get_item_count(self, user_id: int, item_id: str) -> int:
        return await self.item_repo.get_item_count(user_id, item_id)

    async def get_weapons(self, user_id: int) -> list:
        return await self.item_repo.get_user_weapons(user_id)

    async def equip_weapon(self, user_id: int, weapon_id: str) -> bool:
        weapon = await self.item_repo.get_weapon(weapon_id)
        if not weapon or weapon.owner_id != user_id:
            return False
        return await self.item_repo.equip_weapon(user_id, weapon_id)

    async def unequip_weapon(self, user_id: int, weapon_id: str) -> bool:
        weapon = await self.item_repo.get_weapon(weapon_id)
        if not weapon or weapon.owner_id != user_id:
            return False
        return await self.item_repo.unequip_weapon(user_id, weapon_id)

    async def get_equipped_weapon(self, user_id: int):
        return await self.item_repo.get_equipped_weapon(user_id)

    async def sell_item(self, user_id: int, item_id: str, quantity: int = 1) -> int:
        item = await self.item_repo.get_item(item_id)
        if not item:
            return 0

        count = await self.item_repo.get_item_count(user_id, item_id)
        if count < quantity:
            return 0

        total_value = item.sell_price * quantity
        removed = await self.item_repo.remove_from_inventory(user_id, item_id, quantity)
        if removed:
            await self.user_repo.add_orbs(user_id, total_value)
            return total_value
        return 0

    async def use_item(self, user_id: int, item_id: str) -> dict:
        item = await self.item_repo.get_item(item_id)
        if not item or not item.consumable:
            return {"success": False, "message": "Item not found or not consumable"}

        has = await self.item_repo.has_item(user_id, item_id)
        if not has:
            return {"success": False, "message": "You don't have this item"}

        await self.item_repo.remove_from_inventory(user_id, item_id)
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}

        for effect in item.effects:
            if effect.stat == "hp":
                heal = int(effect.value)
                new_hp = min(user.stats.max_hp, user.stats.hp + heal)
                user.stats.hp = new_hp
            elif effect.stat == "energy":
                new_energy = min(user.stats.max_energy, user.stats.energy + int(effect.value))
                user.stats.energy = new_energy
            elif effect.stat == "mana":
                new_mana = min(user.stats.max_mana, user.stats.mana + int(effect.value))
                user.stats.mana = new_mana

        await self.user_repo.update_stats(user_id, user.stats)
        return {"success": True, "message": f"Used {item.name}!"}
