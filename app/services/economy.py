import random
from typing import Optional
from app.config import Config
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository


class EconomyService:
    def __init__(self):
        self.user_repo = UserRepository()
        self.item_repo = ItemRepository()

    async def add_orbs(self, user_id: int, amount: int) -> bool:
        if amount <= 0:
            return False
        return await self.user_repo.add_orbs(user_id, amount)

    async def remove_orbs(self, user_id: int, amount: int) -> bool:
        if amount <= 0:
            return False
        return await self.user_repo.remove_orbs(user_id, amount)

    async def add_gems(self, user_id: int, amount: int) -> bool:
        if amount <= 0:
            return False
        return await self.user_repo.add_gems(user_id, amount)

    async def transfer_orbs(self, from_id: int, to_id: int, amount: int) -> bool:
        if amount <= 0:
            return False
        removed = await self.user_repo.remove_orbs(from_id, amount)
        if not removed:
            return False
        await self.user_repo.add_orbs(to_id, amount)
        return True

    async def get_balance(self, user_id: int) -> dict:
        user = await self.user_repo.get(user_id)
        if not user:
            return {"orbs": 0, "gems": 0, "tokens": 0, "event_coins": 0}
        return {
            "orbs": user.orbs,
            "gems": user.gems,
            "tokens": user.tokens,
            "event_coins": user.event_coins,
            "guild_coins": user.guild_coins,
        }

    async def calculate_battle_rewards(self, user: "UserModel", won: bool) -> dict:
        base_xp = random.randint(50, 150) if won else random.randint(10, 30)
        base_orbs = random.randint(20, 60) if won else random.randint(5, 15)

        level_bonus = 1 + (user.level * 0.02)
        luck_bonus = 1 + (user.stats.luck / 100)

        xp = int(base_xp * level_bonus * luck_bonus)
        orbs = int(base_orbs * level_bonus * luck_bonus)

        if user.win_streak >= 5:
            streak_mult = 1 + (min(user.win_streak, 20) * 0.1)
            xp = int(xp * streak_mult)
            orbs = int(orbs * streak_mult)

        return {"xp": xp, "orbs": orbs}

    async def has_enough(self, user_id: int, currency: str, amount: int) -> bool:
        balances = await self.get_balance(user_id)
        return balances.get(currency, 0) >= amount
