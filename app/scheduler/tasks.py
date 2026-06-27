from datetime import datetime
from app.config import Config
from app.core.database import Database
from app.repositories.match_repo import MatchRepository
from app.repositories.user_repo import UserRepository
from app.repositories.shop_repo import ShopRepository
from app.repositories.leaderboard_repo import LeaderboardRepository
from app.services.season_service import SeasonService
from app.services.shop_service import ShopService


class SchedulerTasks:
    def __init__(self):
        self.match_repo = MatchRepository()
        self.user_repo = UserRepository()
        self.shop_repo = ShopRepository()
        self.leaderboard_repo = LeaderboardRepository()
        self.season_service = SeasonService()
        self.shop_service = ShopService()

    async def cleanup_stale_matches(self):
        matches = await self.match_repo.get_active_matches()
        now = datetime.utcnow()
        for match in matches:
            if match.created_at:
                elapsed = (now - match.created_at).total_seconds()
                if elapsed > Config.MATCHMAKING_TIMEOUT:
                    await self.match_repo.update_match(match.match_id, {"status": "timeout"})

    async def refresh_shop(self):
        await self.shop_service.refresh_shop()

    async def check_season_end(self):
        season = await self.season_service.get_current_season()
        if season and season.end_date:
            if datetime.utcnow() >= season.end_date:
                await self.season_service.end_season()

    async def daily_reset(self):
        users = await self.user_repo.get_all_users()
        for user in users:
            user.stats.energy = user.stats.max_energy
            user.stats.mana = user.stats.max_mana
            await self.user_repo.update_stats(user.user_id, user.stats)

    async def respawn_bosses(self):
        from app.repositories.boss_repo import BossRepository
        boss_repo = BossRepository()
        bosses = await boss_repo.get_all_bosses()
        for boss in bosses:
            if not boss.is_alive and boss.defeated_at:
                elapsed = (datetime.utcnow() - boss.defeated_at).total_seconds()
                if elapsed >= boss.respawn_time:
                    await boss_repo.respawn_boss(boss.boss_id)

    async def update_leaderboards(self):
        season = await self.season_service.get_current_season()
        if not season:
            return

        top_level = await self.user_repo.get_top("level", 100)
        for i, user in enumerate(top_level):
            from app.models.season import LeaderboardEntry
            entry = LeaderboardEntry(
                user_id=user.user_id,
                username=user.username or user.first_name,
                score=user.level,
                rank=i + 1,
                season_id=season.season_id,
                category="level",
            )
            await self.leaderboard_repo.update_entry(entry)

        top_wins = await self.user_repo.get_top("wins", 100)
        for i, user in enumerate(top_wins):
            from app.models.season import LeaderboardEntry
            entry = LeaderboardEntry(
                user_id=user.user_id,
                username=user.username or user.first_name,
                score=user.wins,
                rank=i + 1,
                season_id=season.season_id,
                category="wins",
            )
            await self.leaderboard_repo.update_entry(entry)
