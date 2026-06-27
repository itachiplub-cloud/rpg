import uuid
from datetime import datetime, timedelta
from typing import Optional
from app.config import Config
from app.models.season import SeasonModel, SeasonReward, LeaderboardEntry
from app.models.enums import SeasonStatus
from app.repositories.season_repo import SeasonRepository
from app.repositories.leaderboard_repo import LeaderboardRepository
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository


class SeasonService:
    def __init__(self):
        self.season_repo = SeasonRepository()
        self.leaderboard_repo = LeaderboardRepository()
        self.user_repo = UserRepository()
        self.item_repo = ItemRepository()

    async def get_current_season(self) -> Optional[SeasonModel]:
        return await self.season_repo.get_active_season()

    async def get_or_create_current_season(self) -> SeasonModel:
        season = await self.season_repo.get_active_season()
        if season:
            return season

        last_season = await self.season_repo.get_previous_season()
        number = (last_season.number + 1) if last_season else 1
        now = datetime.utcnow()

        season = SeasonModel(
            season_id=f"season_{uuid.uuid4().hex[:8]}",
            name=f"Season {number}",
            number=number,
            status=SeasonStatus.ACTIVE,
            start_date=now,
            end_date=now + timedelta(days=Config.SEASON_DURATION_DAYS),
            rewards=[
                SeasonReward(rank_min=1, rank_max=1, rewards={"orbs": 5000, "gems": 100}, title="Season Champion"),
                SeasonReward(rank_min=2, rank_max=3, rewards={"orbs": 3000, "gems": 50}),
                SeasonReward(rank_min=4, rank_max=10, rewards={"orbs": 1000, "gems": 20}),
                SeasonReward(rank_min=11, rank_max=50, rewards={"orbs": 500}),
                SeasonReward(rank_min=51, rank_max=100, rewards={"orbs": 200}),
            ],
        )
        await self.season_repo.create_season(season)
        return season

    async def add_points(self, user_id: int, points: int) -> int:
        season = await self.get_or_create_current_season()
        user = await self.user_repo.get(user_id)
        if not user:
            return 0

        new_points = user.season_points + points
        await self.user_repo.update(user_id, {"season_points": new_points, "current_season_id": season.season_id})

        entry = LeaderboardEntry(
            user_id=user_id,
            username=user.username or user.first_name,
            score=new_points,
            season_id=season.season_id,
            category="pvp",
        )
        await self.leaderboard_repo.update_entry(entry)

        return new_points

    async def end_season(self) -> Optional[SeasonModel]:
        season = await self.season_repo.end_active_season()
        if not season:
            return None

        for reward_tier in season.rewards:
            top_players = await self.leaderboard_repo.get_top(
                "pvp", season.season_id, reward_tier.rank_max
            )
            for entry in top_players:
                if entry.rank < reward_tier.rank_min:
                    continue
                for currency, amount in reward_tier.rewards.items():
                    if currency == "orbs":
                        await self.user_repo.add_orbs(entry.user_id, amount)
                    elif currency == "gems":
                        await self.user_repo.add_gems(entry.user_id, amount)

                if reward_tier.title:
                    await self.user_repo.update(entry.user_id, {"title": reward_tier.title})

        return season

    async def get_leaderboard(self, category: str = "pvp", limit: int = 10) -> list[LeaderboardEntry]:
        season = await self.get_or_create_current_season()
        return await self.leaderboard_repo.get_top(category, season.season_id, limit)

    async def get_user_rank(self, user_id: int, category: str = "pvp") -> Optional[LeaderboardEntry]:
        season = await self.get_or_create_current_season()
        return await self.leaderboard_repo.get_user_rank(user_id, category, season.season_id)

    async def add_battle_pass_xp(self, user_id: int, amount: int) -> int:
        user = await self.user_repo.get(user_id)
        if not user:
            return 0

        new_xp = user.battle_pass_xp + amount
        new_level = user.battle_pass_level + (new_xp // 1000)
        new_xp = new_xp % 1000

        await self.user_repo.update(user_id, {
            "battle_pass_xp": new_xp,
            "battle_pass_level": new_level,
        })
        return new_level - user.battle_pass_level
