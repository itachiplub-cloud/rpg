from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from app.repositories.user_repo import UserRepository
from app.middlewares.registration import RegistrationMiddleware

user_repo = UserRepository()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("leaderboard"))
    async def leaderboard_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        await message.reply(
            "🏆 **Leaderboard**\n\nSelect a category:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⭐ Level", callback_data="lb_level"),
                 InlineKeyboardButton("⚔️ Wins", callback_data="lb_wins")],
                [InlineKeyboardButton("📊 MMR", callback_data="lb_mmr"),
                 InlineKeyboardButton("💰 Orbs", callback_data="lb_orbs")],
                [InlineKeyboardButton("👹 Boss Damage", callback_data="lb_boss_damage"),
                 InlineKeyboardButton("🏰 Dungeon Clears", callback_data="lb_dungeon_clears")],
            ])
        )

    @app.on_message(filters.command("top"))
    async def top_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        args = message.text.split()
        category = args[1] if len(args) > 1 else "level"

        top = await user_repo.get_top(category, 10)
        category_name = category.replace("_", " ").title()

        text = f"🏆 **Top 10 - {category_name}**\n\n"
        for i, u in enumerate(top, 1):
            score_map = {
                "level": u.level,
                "wins": u.wins,
                "mmr": u.mmr,
                "orbs": u.orbs,
                "boss_damage": u.total_boss_damage,
                "dungeon_clears": u.dungeon_clears,
            }
            score = score_map.get(category, u.level)
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"#{i}"
            text += f"{medal} {u.display_name} - {score:,}\n"

        await message.reply(text)
