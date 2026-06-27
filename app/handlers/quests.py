from datetime import datetime, timedelta
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.middlewares.registration import RegistrationMiddleware

user_repo = UserRepository()
item_repo = ItemRepository()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("daily"))
    async def daily_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user = await user_repo.get(message.from_user.id)
        if not user:
            return

        now = datetime.utcnow()
        if user.last_daily:
            delta = now - user.last_daily
            if delta.total_seconds() < 86400:
                remaining = 86400 - delta.total_seconds()
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)
                await message.reply(
                    f"⏳ Daily reward already claimed!\n"
                    f"Next reward in {hours}h {minutes}m"
                )
                return

        streak = (user.daily_streak or 0) + 1
        bonus_orbs = 50 + (streak * 10)
        bonus_xp = 200 + (streak * 25)

        await user_repo.add_orbs(user.user_id, bonus_orbs)
        await user_repo.add_xp(user.user_id, bonus_xp)
        await user_repo.update(user.user_id, {
            "last_daily": now,
            "daily_streak": streak,
        })

        await message.reply(
            f"📅 **Daily Reward Claimed!**\n\n"
            f"Streak: {streak} days 🔥\n"
            f"+{bonus_orbs} 💠 Orbs\n"
            f"+{bonus_xp} ⭐ XP\n\n"
            f"Come back tomorrow for more!"
        )

    @app.on_message(filters.command("weekly"))
    async def weekly_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user = await user_repo.get(message.from_user.id)
        if not user:
            return

        now = datetime.utcnow()
        if user.last_weekly:
            delta = now - user.last_weekly
            if delta.total_seconds() < 604800:
                remaining = 604800 - delta.total_seconds()
                days = int(remaining // 86400)
                hours = int((remaining % 86400) // 3600)
                await message.reply(
                    f"⏳ Weekly reward already claimed!\n"
                    f"Next reward in {days}d {hours}h"
                )
                return

        reward_orbs = 500
        reward_gems = 10
        reward_xp = 2000

        await user_repo.add_orbs(user.user_id, reward_orbs)
        await user_repo.add_xp(user.user_id, reward_xp)
        await user_repo.add_gems(user.user_id, reward_gems)
        await user_repo.update(user.user_id, {"last_weekly": now})

        await message.reply(
            f"📅 **Weekly Reward Claimed!**\n\n"
            f"+{reward_orbs} 💠 Orbs\n"
            f"+{reward_gems} 💎 Gems\n"
            f"+{reward_xp} ⭐ XP"
        )

    @app.on_message(filters.command("season"))
    async def season_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        from app.services.season_service import SeasonService
        season_service = SeasonService()

        season = await season_service.get_current_season()
        if not season:
            await message.reply("No active season.")
            return

        user = await user_repo.get(message.from_user.id)
        remaining = season.end_date - datetime.utcnow()
        days = remaining.days if remaining.days > 0 else 0

        await message.reply(
            f"🏆 **Current Season**\n\n"
            f"**{season.name}**\n"
            f"{season.description}\n\n"
            f"⏳ Time Remaining: {days} days\n"
            f"⭐ Your Points: {user.season_points if user else 0}\n"
            f"📅 Started: {season.start_date.strftime('%Y-%m-%d')}\n"
            f"🔚 Ends: {season.end_date.strftime('%Y-%m-%d')}\n\n"
            f"Win matches to earn season points!\n"
            f"Top players get exclusive rewards."
        )
