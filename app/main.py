import asyncio
import logging
import sys

from pyrogram import Client
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import Config
from app.core.database import Database
from app.scheduler.tasks import SchedulerTasks


logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def register_all_handlers(app: Client):
    from app.handlers import lobby
    from app.handlers import battle
    from app.handlers import boss
    from app.handlers import dungeon
    from app.handlers import admin
    from app.handlers import profile
    from app.handlers import quests
    from app.handlers import leaderboard
    from app.handlers import shop

    lobby.register_handlers(app)
    battle.register_handlers(app)
    boss.register_handlers(app)
    dungeon.register_handlers(app)
    admin.register_handlers(app)
    profile.register_handlers(app)
    quests.register_handlers(app)
    leaderboard.register_handlers(app)
    shop.register_handlers(app)

    logger.info("All handlers registered")


def setup_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    tasks = SchedulerTasks()

    scheduler.add_job(tasks.cleanup_stale_matches, "interval", minutes=5)
    scheduler.add_job(tasks.check_season_end, "interval", hours=1)
    scheduler.add_job(tasks.update_leaderboards, "interval", hours=6)
    scheduler.add_job(tasks.respawn_bosses, "interval", minutes=5)
    scheduler.add_job(tasks.daily_reset, "cron", hour=Config.DAILY_RESET_HOUR)
    scheduler.add_job(tasks.refresh_shop, "interval", hours=Config.SHOP_REFRESH_HOURS)

    logger.info("Scheduler configured")
    return scheduler


async def main():
    logger.info("Starting Shadow Legends RPG Bot...")

    await Database.connect()
    logger.info("Database connected")

    app = Client(
        "shadow_legends_bot",
        api_id=Config.API_ID,
        api_hash=Config.API_HASH,
        bot_token=Config.BOT_TOKEN,
        workers=16,
    )

    register_all_handlers(app)
    scheduler = setup_scheduler()
    scheduler.start()

    try:
        logger.info("Bot is running...")
        await app.run()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        scheduler.shutdown()
        await Database.disconnect()
        logger.info("Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
