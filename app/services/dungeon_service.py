import random
import uuid
from datetime import datetime
from typing import Optional
from app.config import Config
from app.models.user import UserModel
from app.models.item import WeaponModel
from app.models.boss import DungeonModel, DungeonRoom
from app.repositories.boss_repo import BossRepository
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.services.battle_engine import BattleEngine
from app.services.loot_service import LootService


class DungeonService:
    def __init__(self):
        self.boss_repo = BossRepository()
        self.user_repo = UserRepository()
        self.item_repo = ItemRepository()
        self.battle = BattleEngine()
        self.loot = LootService()

    async def enter_dungeon(self, user: UserModel, dungeon_id: str, weapon: Optional[WeaponModel]) -> dict:
        dungeon = await self.boss_repo.get_dungeon(dungeon_id)
        if not dungeon:
            return {"success": False, "message": "Dungeon not found"}

        if user.level < dungeon.level_required:
            return {"success": False, "message": f"Level {dungeon.level_required} required"}

        results = []
        total_xp = 0
        total_orbs = 0
        dropped_items = []
        total_damage = 0

        for room in dungeon.rooms:
            room_result = await self._fight_room(user, room, weapon)
            results.append(room_result)
            total_xp += room_result["xp"]
            total_orbs += room_result["orbs"]
            total_damage += room_result["damage_dealt"]
            if room_result.get("item"):
                dropped_items.append(room_result["item"])
            if not room_result["won"]:
                break

        if dungeon.boss_room and len([r for r in results if r["won"]]) == len(dungeon.rooms):
            boss_result = await self._fight_room(user, dungeon.boss_room, weapon)
            results.append(boss_result)
            total_xp += boss_result["xp"]
            total_orbs += boss_result["orbs"]
            total_damage += boss_result["damage_dealt"]
            if boss_result.get("item"):
                dropped_items.append(boss_result["item"])

        all_won = all(r["won"] for r in results)
        await self.user_repo.add_xp(user.user_id, total_xp)
        await self.user_repo.add_orbs(user.user_id, total_orbs)
        await self.user_repo.increment_stat(user.user_id, "dungeon_clears")
        await self.user_repo.increment_stat(user.user_id, "total_dungeons")
        await self.user_repo.increment_stat(user.user_id, "total_damage_dealt", total_damage)

        return {
            "success": True,
            "won": all_won,
            "results": results,
            "total_xp": total_xp,
            "total_orbs": total_orbs,
            "dropped_items": dropped_items,
            "total_damage": total_damage,
            "dungeon": dungeon,
        }

    async def _fight_room(self, user: UserModel, room: DungeonRoom, weapon: Optional[WeaponModel]) -> dict:
        room_hp = room.enemy_hp
        player_hp = user.stats.hp
        damage_dealt = 0
        turns = 0

        while room_hp > 0 and player_hp > 0 and turns < 20:
            dmg, crit, miss = self.battle.calculate_damage(
                user.stats.attack + (weapon.damage if weapon else 0),
                room.enemy_defense,
                user.stats.crit_rate + (weapon.crit_rate_bonus if weapon else 0),
                user.stats.crit_damage + (weapon.crit_damage_bonus if weapon else 0),
                user.stats.luck + (weapon.luck_bonus if weapon else 0),
            )
            if not miss:
                room_hp -= dmg
                damage_dealt += dmg

            enemy_dmg, _, _ = self.battle.calculate_damage(
                room.enemy_attack,
                user.stats.defense + (weapon.defense_bonus if weapon else 0),
                5, 100, 0,
            )
            player_hp -= enemy_dmg
            turns += 1

        won = room_hp <= 0

        item_drop = None
        if won and random.random() < 0.3:
            drop = await self.loot.roll_drop(user.stats.luck, user.pity_counter)
            if drop:
                await self.item_repo.add_to_inventory(user.user_id, drop.item_id)
                item_drop = drop

        return {
            "won": won,
            "room": room,
            "damage_dealt": damage_dealt,
            "turns": turns,
            "xp": room.xp_reward if won else 0,
            "orbs": room.orb_reward if won else 0,
            "item": item_drop,
        }

    async def get_available_dungeons(self) -> list:
        return await self.boss_repo.get_all_dungeons()
