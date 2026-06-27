import random
import uuid
from typing import Optional
from app.config import Config
from app.models.enums import Rarity, ItemType, WeaponType
from app.models.item import ItemModel, WeaponModel
from app.repositories.item_repo import ItemRepository
from app.repositories.user_repo import UserRepository


class LootService:
    def __init__(self):
        self.item_repo = ItemRepository()
        self.user_repo = UserRepository()

    def roll_rarity(self, luck: float = 5.0, pity: int = 0) -> Rarity:
        rates = {
            Rarity.COMMON: Config.DROP_RATE_COMMON,
            Rarity.UNCOMMON: Config.DROP_RATE_UNCOMMON,
            Rarity.RARE: Config.DROP_RATE_RARE,
            Rarity.EPIC: Config.DROP_RATE_EPIC,
            Rarity.LEGENDARY: Config.DROP_RATE_LEGENDARY,
            Rarity.MYTHIC: Config.DROP_RATE_MYTHIC,
            Rarity.ANCIENT: Config.DROP_RATE_ANCIENT,
            Rarity.DIVINE: Config.DROP_RATE_DIVINE,
            Rarity.CELESTIAL: Config.DROP_RATE_CELESTIAL,
        }

        luck_mult = 1 + (luck / 100)

        if pity >= Config.PITY_MYTHIC_GUARANTEE:
            return Rarity.MYTHIC

        if pity >= Config.PITY_COUNTER_MAX:
            rates[Rarity.RARE] *= 2
            rates[Rarity.EPIC] *= 1.5

        adjusted = {k: v * luck_mult for k, v in rates.items()}
        total = sum(adjusted.values())
        roll = random.uniform(0, total)
        cumulative = 0.0

        for rarity, chance in adjusted.items():
            cumulative += chance
            if roll <= cumulative:
                return rarity

        return Rarity.COMMON

    async def roll_drop(self, luck: float = 5.0, pity: int = 0, table_id: Optional[str] = None) -> Optional[ItemModel]:
        rarity = self.roll_rarity(luck, pity)
        items = await self.item_repo.get_items_by_rarity(rarity)
        if not items:
            return None
        return random.choice(items)

    async def roll_weapon(self, rarity: Rarity, owner_id: int, weapon_type: Optional[str] = None) -> WeaponModel:
        if not weapon_type:
            weapon_type = random.choice([wt.value for wt in WeaponType])

        base_damage = {
            Rarity.COMMON: 10,
            Rarity.UNCOMMON: 25,
            Rarity.RARE: 50,
            Rarity.EPIC: 100,
            Rarity.LEGENDARY: 200,
            Rarity.MYTHIC: 400,
            Rarity.ANCIENT: 800,
            Rarity.DIVINE: 1500,
            Rarity.CELESTIAL: 3000,
        }

        rarity_mult = {
            Rarity.COMMON: 1.0,
            Rarity.UNCOMMON: 1.5,
            Rarity.RARE: 2.5,
            Rarity.EPIC: 4.0,
            Rarity.LEGENDARY: 6.5,
            Rarity.MYTHIC: 10.0,
            Rarity.ANCIENT: 15.0,
            Rarity.DIVINE: 22.0,
            Rarity.CELESTIAL: 35.0,
        }

        base = base_damage.get(rarity, 10)
        mult = rarity_mult.get(rarity, 1.0)
        damage = int(base * mult * random.uniform(0.9, 1.1))

        rarity_names = {
            Rarity.COMMON: "Iron",
            Rarity.UNCOMMON: "Steel",
            Rarity.RARE: "Enchanted",
            Rarity.EPIC: "Mythril",
            Rarity.LEGENDARY: "Shadow",
            Rarity.MYTHIC: "Divine",
            Rarity.ANCIENT: "Eternal",
            Rarity.DIVINE: "Celestial",
            Rarity.CELESTIAL: "Transcendent",
        }

        prefix = rarity_names.get(rarity, "Iron")
        type_name = weapon_type.replace("_", " ").title()

        weapon = WeaponModel(
            weapon_id=f"wpn_{uuid.uuid4().hex[:12]}",
            owner_id=owner_id,
            name=f"{prefix} {type_name}",
            weapon_type=weapon_type,
            rarity=rarity,
            damage=damage,
            crit_rate_bonus=random.uniform(0, 5 * mult),
            crit_damage_bonus=random.uniform(0, 10 * mult),
            speed_bonus=int(random.uniform(0, 3 * mult)),
            defense_bonus=int(random.uniform(0, 5 * mult)),
            hp_bonus=int(random.uniform(0, 20 * mult)),
            luck_bonus=random.uniform(0, mult),
        )

        await self.item_repo.create_weapon(weapon)
        return weapon

    def calculate_xp_reward(self, level: int, won: bool) -> int:
        base = 100 if won else 25
        return int(base * (1 + level * 0.05))

    def calculate_orb_reward(self, level: int, won: bool) -> int:
        base = 50 if won else 10
        return int(base * (1 + level * 0.03))
