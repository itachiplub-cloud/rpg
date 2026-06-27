import uuid
from datetime import datetime
from typing import Optional
from app.config import Config
from app.models.enums import AdminLevel, Rarity
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository


class AdminService:
    def __init__(self):
        self.user_repo = UserRepository()
        self.item_repo = ItemRepository()

    def check_permission(self, user_id: int, required_level: AdminLevel) -> bool:
        if required_level == AdminLevel.OWNER:
            return Config.is_owner(user_id)
        elif required_level == AdminLevel.SUPER_ADMIN:
            return Config.is_super_admin(user_id)
        elif required_level == AdminLevel.ADMIN:
            return Config.is_admin(user_id)
        elif required_level == AdminLevel.MODERATOR:
            return Config.is_admin(user_id)
        return False

    async def give_item(self, user_id: int, item_id: str, quantity: int = 1) -> dict:
        item = await self.item_repo.get_item(item_id)
        if not item:
            return {"success": False, "message": "Item not found"}
        await self.item_repo.add_to_inventory(user_id, item_id, quantity)
        return {"success": True, "message": f"Gave {quantity}x {item.name} to user {user_id}"}

    async def give_weapon(self, user_id: int, rarity: str = "common") -> dict:
        from app.services.loot_service import LootService
        loot = LootService()
        rarity_enum = Rarity.from_value(rarity)
        weapon = await loot.roll_weapon(rarity_enum, user_id)
        return {"success": True, "message": f"Gave {weapon.name} to user {user_id}", "weapon": weapon}

    async def set_level(self, user_id: int, level: int) -> dict:
        if level < 1 or level > Config.MAX_LEVEL:
            return {"success": False, "message": f"Level must be between 1 and {Config.MAX_LEVEL}"}
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}
        await self.user_repo.update(user_id, {"level": level, "xp": 0})
        return {"success": True, "message": f"Set {user_id} level to {level}"}

    async def set_orbs(self, user_id: int, amount: int) -> dict:
        if amount < 0:
            return {"success": False, "message": "Amount must be non-negative"}
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}
        await self.user_repo.update(user_id, {"orbs": amount})
        return {"success": True, "message": f"Set {user_id} orbs to {amount}"}

    async def set_luck(self, user_id: int, luck: float) -> dict:
        if luck < 0 or luck > 100:
            return {"success": False, "message": "Luck must be between 0 and 100"}
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}
        user.stats.luck = luck
        await self.user_repo.update_stats(user_id, user.stats)
        return {"success": True, "message": f"Set {user_id} luck to {luck}%"}

    async def set_hp(self, user_id: int, hp: int) -> dict:
        if hp < 1:
            return {"success": False, "message": "HP must be positive"}
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}
        user.stats.max_hp = hp
        user.stats.hp = hp
        await self.user_repo.update_stats(user_id, user.stats)
        return {"success": True, "message": f"Set {user_id} HP to {hp}"}

    async def set_energy(self, user_id: int, energy: int) -> dict:
        if energy < 1:
            return {"success": False, "message": "Energy must be positive"}
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}
        user.stats.max_energy = energy
        user.stats.energy = energy
        await self.user_repo.update_stats(user_id, user.stats)
        return {"success": True, "message": f"Set {user_id} Energy to {energy}"}

    async def set_rank(self, user_id: int, rank: str) -> dict:
        valid_ranks = ["bronze", "silver", "gold", "platinum", "diamond", "master", "grandmaster", "legend", "mythic"]
        if rank.lower() not in valid_ranks:
            return {"success": False, "message": f"Invalid rank. Valid: {', '.join(valid_ranks)}"}
        await self.user_repo.update(user_id, {"arena_rank": rank.lower()})
        return {"success": True, "message": f"Set {user_id} rank to {rank}"}

    async def reset_player(self, user_id: int) -> dict:
        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}

        from app.models.user import UserModel
        fresh = UserModel(user_id=user_id, username=user.username, first_name=user.first_name)
        await self.user_repo.update(user_id, {
            "level": 1, "xp": 0, "orbs": Config.STARTING_ORBS, "gems": 0,
            "wins": 0, "losses": 0, "draws": 0, "mmr": Config.MMR_DEFAULT,
            "stats": fresh.stats.model_dump(),
            "total_matches": 0, "total_damage_dealt": 0, "total_damage_taken": 0,
            "total_critical_hits": 0, "total_boss_damage": 0, "dungeon_clears": 0,
            "boss_kills": 0, "total_dungeons": 0, "total_boss_fights": 0,
            "win_streak": 0, "best_win_streak": 0, "season_points": 0,
            "equipped_weapon": None, "equipped_armor": None, "equipped_accessory": None,
            "equipped_pet": None, "title": "",
        })
        return {"success": True, "message": f"Reset {user_id}"}

    async def ban_user(self, user_id: int) -> dict:
        await self.user_repo.update(user_id, {"is_banned": True})
        return {"success": True, "message": f"Banned {user_id}"}

    async def unban_user(self, user_id: int) -> dict:
        await self.user_repo.update(user_id, {"is_banned": False})
        return {"success": True, "message": f"Unbanned {user_id}"}
