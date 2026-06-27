import random
import uuid
from datetime import datetime
from typing import Optional
from app.models.user import UserModel
from app.models.item import WeaponModel
from app.models.boss import BossModel
from app.repositories.boss_repo import BossRepository
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.services.battle_engine import BattleEngine
from app.services.loot_service import LootService


class BossService:
    def __init__(self):
        self.boss_repo = BossRepository()
        self.user_repo = UserRepository()
        self.item_repo = ItemRepository()
        self.battle = BattleEngine()
        self.loot = LootService()

    async def fight_boss(self, user: UserModel, boss_id: str, weapon: Optional[WeaponModel]) -> dict:
        boss = await self.boss_repo.get_boss(boss_id)
        if not boss:
            return {"success": False, "message": "Boss not found"}

        if not boss.is_alive:
            return {"success": False, "message": "Boss has been defeated. Waiting for respawn."}

        if user.level < boss.min_level:
            return {"success": False, "message": f"Level {boss.min_level} required"}

        boss_hp = boss.hp
        boss_max_hp = boss.max_hp
        player_hp = user.stats.max_hp
        turns = 0
        total_player_damage = 0
        total_boss_damage = 0
        crits = 0
        action_log = []

        weapon_dmg = weapon.damage if weapon else 0
        weapon_crit = weapon.crit_rate_bonus if weapon else 0
        weapon_crit_dmg = weapon.crit_damage_bonus if weapon else 0
        weapon_def = weapon.defense_bonus if weapon else 0
        weapon_luck = weapon.luck_bonus if weapon else 0

        while boss_hp > 0 and player_hp > 0 and turns < 30:
            turns += 1

            player_dmg, crit, miss = self.battle.calculate_damage(
                user.stats.attack + weapon_dmg,
                boss.defense,
                user.stats.crit_rate + weapon_crit,
                user.stats.crit_damage + weapon_crit_dmg,
                user.stats.luck + weapon_luck,
            )
            if not miss:
                boss_hp -= player_dmg
                total_player_damage += player_dmg
                if crit:
                    crits += 1
                action_log.append(f"You strike for {player_dmg} damage{' (CRIT!)' if crit else ''}")

            if boss_hp <= 0:
                action_log.append("Boss defeated!")
                break

            boss_dmg, boss_crit, boss_miss = self.battle.calculate_damage(
                boss.attack,
                user.stats.defense + weapon_def,
                boss.crit_rate,
                boss.crit_damage,
                0,
            )
            if not boss_miss:
                player_hp -= boss_dmg
                total_boss_damage += boss_dmg
                action_log.append(f"Boss strikes for {boss_dmg} damage{' (CRIT!)' if boss_crit else ''}")

        won = boss_hp <= 0

        if won:
            await self.boss_repo.defeat_boss(boss_id, user.user_id)
            await self.user_repo.add_xp(user.user_id, boss.xp_reward)
            await self.user_repo.add_orbs(user.user_id, boss.orb_reward)
            await self.user_repo.increment_stat(user.user_id, "boss_kills")
            await self.user_repo.increment_stat(user.user_id, "total_boss_damage", total_player_damage)
            await self.user_repo.increment_stat(user.user_id, "total_boss_fights")

            dropped_item = None
            for drop in boss.drops:
                if random.random() * 100 < drop.chance:
                    item = await self.item_repo.get_item(drop.item_id)
                    if item:
                        qty = random.randint(drop.min_quantity, drop.max_quantity)
                        await self.item_repo.add_to_inventory(user.user_id, drop.item_id, qty)
                        dropped_item = item
                        break

            return {
                "success": True,
                "won": True,
                "boss": boss,
                "turns": turns,
                "player_damage": total_player_damage,
                "boss_damage": total_boss_damage,
                "crits": crits,
                "xp_reward": boss.xp_reward,
                "orb_reward": boss.orb_reward,
                "dropped_item": dropped_item,
                "action_log": action_log,
            }

        return {
            "success": True,
            "won": False,
            "boss": boss,
            "turns": turns,
            "player_damage": total_player_damage,
            "boss_damage": total_boss_damage,
            "crits": crits,
            "xp_reward": 0,
            "orb_reward": 0,
            "dropped_item": None,
            "action_log": action_log,
        }

    async def get_available_bosses(self) -> list:
        return await self.boss_repo.get_all_bosses()
