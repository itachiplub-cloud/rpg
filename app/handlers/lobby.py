from datetime import datetime
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from app.config import Config
from app.core.database import Database
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.services.matchmaking import MatchmakingService
from app.services.economy import EconomyService
from app.services.season_service import SeasonService
from app.utils.constants import RANK_ICONS, STAT_ICONS
from app.middlewares.registration import RegistrationMiddleware
from app.handlers.errors import handle_error
from app.handlers.boss import fight_boss_callback
from app.handlers.dungeon import enter_dungeon_callback
from app.handlers.battle import handle_weapon_selection

user_repo = UserRepository()
item_repo = ItemRepository()
matchmaking = MatchmakingService()
economy = EconomyService()
season_service = SeasonService()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("start"))
    async def start_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        await message.reply(
            "Welcome to **Shadow Legends RPG**!\n\n"
            "⚔️ Battle players worldwide\n"
            "🏆 Climb the leaderboards\n"
            "👹 Fight epic bosses\n"
            "🏰 Conquer dungeons\n"
            "💎 Collect legendary items\n\n"
            "Use /lobby to begin your adventure!"
        )

    @app.on_message(filters.command("lobby"))
    async def lobby_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user = await user_repo.get(message.from_user.id)
        if not user:
            return

        await message.reply(
            f"🏰 **Main Lobby**\n\n"
            f"Welcome, {user.display_name}!\n"
            f"Level: {user.level} | Rank: {user.arena_rank.upper()}\n"
            f"Wins: {user.wins} | Losses: {user.losses}\n"
            f"MMR: {user.mmr}\n\n"
            f"Choose your action:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Find Match", callback_data="find_match"),
                 InlineKeyboardButton("👤 Profile", callback_data="profile")],
                [InlineKeyboardButton("🗡️ Weapons", callback_data="weapons"),
                 InlineKeyboardButton("🎒 Inventory", callback_data="inventory")],
                [InlineKeyboardButton("👹 Bosses", callback_data="bosses"),
                 InlineKeyboardButton("🏰 Dungeons", callback_data="dungeons")],
                [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"),
                 InlineKeyboardButton("🏪 Shop", callback_data="shop")],
                [InlineKeyboardButton("📅 Daily", callback_data="daily"),
                 InlineKeyboardButton("ℹ️ Help", callback_data="help")],
            ])
        )

    @app.on_callback_query()
    async def callback_handler(client: Client, callback_query: CallbackQuery):
        user_id = callback_query.from_user.id
        data = callback_query.data

        try:
            if data == "profile":
                await show_profile(client, callback_query)
            elif data == "weapons":
                await show_weapons(client, callback_query)
            elif data == "inventory":
                await show_inventory(client, callback_query)
            elif data == "leaderboard":
                await show_leaderboard(client, callback_query)
            elif data == "shop":
                await show_shop(client, callback_query)
            elif data == "daily":
                await claim_daily(client, callback_query)
            elif data == "help":
                await show_help(client, callback_query)
            elif data == "find_match":
                await find_match_handler(client, callback_query)
            elif data == "cancel_matchmaking":
                await cancel_matchmaking(client, callback_query)
            elif data == "bosses":
                await show_bosses(client, callback_query)
            elif data == "dungeons":
                await show_dungeons(client, callback_query)
            elif data == "back_lobby":
                await lobby_callback(client, callback_query)
            elif data.startswith("lb_"):
                await show_leaderboard_category(client, callback_query, data[3:])
            elif data.startswith("buy_"):
                await buy_item_handler(client, callback_query, data[4:])
            elif data.startswith("eq_"):
                await equip_weapon_handler(client, callback_query, data[3:])
            elif data.startswith("select_weapon_"):
                parts = data.split("_", 3)
                if len(parts) >= 4:
                    match_id = parts[2]
                    weapon_id = parts[3]
                    await handle_weapon_selection(client, callback_query, match_id, weapon_id)
            elif data.startswith("fight_boss_"):
                await fight_boss_callback(client, callback_query, data[11:])
            elif data.startswith("dungeon_"):
                await enter_dungeon_callback(client, callback_query, data[8:])

        except Exception as e:
            await handle_error(client, callback_query.message, e)

    async def show_profile(client: Client, callback_query: CallbackQuery):
        user = await user_repo.get(user_id)
        if not user:
            return

        rank_icon = RANK_ICONS.get(user.arena_rank, "")
        weapon = await item_repo.get_equipped_weapon(user_id)

        weapon_text = weapon.name if weapon else "None"
        weapon_power = weapon.power if weapon else 0

        text = (
            f"👤 **{user.display_name}'s Profile**\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"Level: {user.level} | XP: {user.xp}/{user.xp_to_next_level()}\n"
            f"Rank: {rank_icon} {user.arena_rank.upper()}\n"
            f"MMR: {user.mmr} | Title: {user.title or 'None'}\n"
            f"━━━━━━━━━━━━━━\n\n"
            f"📊 **Stats**\n"
            f"❤️ HP: {user.stats.hp}/{user.stats.max_hp}\n"
            f"⚔️ Attack: {user.stats.attack}\n"
            f"🛡️ Defense: {user.stats.defense}\n"
            f"💨 Speed: {user.stats.speed}\n"
            f"⚡ Energy: {user.stats.energy}/{user.stats.max_energy}\n"
            f"🎯 Crit Rate: {user.stats.crit_rate:.1f}%\n"
            f"💥 Crit Damage: {user.stats.crit_damage:.1f}%\n"
            f"🍀 Luck: {user.stats.luck:.1f}%\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"🗡️ Weapon: {weapon_text} (+{weapon_power} power)\n\n"
            f"💰 **Currency**\n"
            f"💠 Orbs: {user.orbs:,}\n"
            f"💎 Gems: {user.gems:,}\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"⚔️ PvP: {user.wins}W / {user.losses}L ({user.win_streak} streak)\n"
            f"👹 Bosses Killed: {user.boss_kills}\n"
            f"🏰 Dungeons Cleared: {user.dungeon_clears}"
        )

        await callback_query.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")]
            ])
        )

    async def show_weapons(client: Client, callback_query: CallbackQuery):
        weapons = await item_repo.get_user_weapons(user_id)
        user = await user_repo.get(user_id)

        if not weapons:
            await callback_query.message.edit_text(
                "You have no weapons! Buy one from the shop.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏪 Shop", callback_data="shop")],
                    [InlineKeyboardButton("◀️ Back", callback_data="back_lobby")],
                ])
            )
            return

        text = "🗡️ **Your Weapons**\n\n"
        keyboard = []
        for wpn in weapons:
            status = "✅" if wpn.equipped else ""
            text += (
                f"{status} **{wpn.name}** [{wpn.rarity.upper()}]\n"
                f"  DMG: {wpn.damage} | Crit: {wpn.crit_rate_bonus:.1f}%\n"
                f"  Upgrade: +{wpn.upgrade_level} | Power: {wpn.power}\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"{'✅ ' if wpn.equipped else ''}{wpn.name}",
                    callback_data=f"eq_{wpn.weapon_id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")])
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    async def show_inventory(client: Client, callback_query: CallbackQuery):
        inventory = await item_repo.get_inventory(user_id)

        if not inventory:
            await callback_query.message.edit_text(
                "Your inventory is empty!",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back", callback_data="back_lobby")]
                ])
            )
            return

        text = "🎒 **Inventory**\n\n"
        for inv_item in inventory[:20]:
            item = await item_repo.get_item(inv_item.item_id)
            if item:
                text += f"{item.name} x{inv_item.quantity}\n"

        text += f"\nShowing {min(len(inventory), 20)} of {len(inventory)} items"
        await callback_query.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")]
            ])
        )

    async def show_leaderboard(client: Client, callback_query: CallbackQuery):
        await callback_query.message.edit_text(
            "🏆 **Leaderboard**\n\nSelect category:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Level", callback_data="lb_level"),
                 InlineKeyboardButton("Wins", callback_data="lb_wins")],
                [InlineKeyboardButton("MMR", callback_data="lb_mmr"),
                 InlineKeyboardButton("Orbs", callback_data="lb_orbs")],
                [InlineKeyboardButton("Boss Damage", callback_data="lb_boss_damage"),
                 InlineKeyboardButton("Dungeon Clears", callback_data="lb_dungeon_clears")],
                [InlineKeyboardButton("◀️ Back", callback_data="back_lobby")],
            ])
        )

    async def show_leaderboard_category(client: Client, callback_query: CallbackQuery, category: str):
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
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            text += f"{medal} {u.display_name} - {score:,}\n"

        user_rank_data = await season_service.get_user_rank(user_id, category)
        rank_info = f"Your Rank: #{user_rank_data.rank}" if user_rank_data else "Unranked"
        text += f"\n{rank_info}"

        await callback_query.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back", callback_data="leaderboard")]
            ])
        )

    async def show_shop(client: Client, callback_query: CallbackQuery):
        from app.services.shop_service import ShopService
        shop_service = ShopService()
        shop = await shop_service.get_shop()

        text = "🏪 **Shop**\n\n"
        keyboard = []
        for item in shop.items[:10]:
            text += f"{item.name} [{item.rarity.upper()}] - {item.price_amount} 💠\n"
            keyboard.append([
                InlineKeyboardButton(f"Buy {item.name}", callback_data=f"buy_{item.item_id}")
            ])

        keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="back_lobby")])
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    async def buy_item_handler(client: Client, callback_query: CallbackQuery, item_id: str):
        from app.services.shop_service import ShopService
        shop_service = ShopService()
        result = await shop_service.buy_item(user_id, item_id)

        await callback_query.answer(result["message"], show_alert=True)
        if result["success"]:
            await show_shop(client, callback_query)

    async def equip_weapon_handler(client: Client, callback_query: CallbackQuery, weapon_id: str):
        from app.services.inventory_service import InventoryService
        inv_service = InventoryService()
        result = await inv_service.equip_weapon(user_id, weapon_id)
        if result:
            await callback_query.answer("Weapon equipped!", show_alert=True)
        else:
            await callback_query.answer("Failed to equip weapon", show_alert=True)
        await show_weapons(client, callback_query)

    async def claim_daily(client: Client, callback_query: CallbackQuery):
        user = await user_repo.get(user_id)
        if not user:
            return

        now = datetime.utcnow()
        if user.last_daily:
            delta = now - user.last_daily
            if delta.total_seconds() < 86400:
                remaining = 86400 - delta.total_seconds()
                hours = int(remaining // 3600)
                minutes = int((remaining % 3600) // 60)
                await callback_query.answer(
                    f"Daily already claimed! Next in {hours}h {minutes}m",
                    show_alert=True,
                )
                return

        streak = user.daily_streak + 1
        bonus_orbs = 50 + (streak * 10)
        bonus_xp = 200 + (streak * 25)

        await user_repo.add_orbs(user_id, bonus_orbs)
        await user_repo.add_xp(user_id, bonus_xp)
        await user_repo.update(user_id, {"last_daily": now, "daily_streak": streak})

        await callback_query.message.edit_text(
            f"📅 **Daily Reward Claimed!**\n\n"
            f"Streak: {streak} days 🔥\n"
            f"+{bonus_orbs} 💠 Orbs\n"
            f"+{bonus_xp} ⭐ XP\n\n"
            f"Come back tomorrow for more!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")]
            ])
        )

    async def show_help(client: Client, callback_query: CallbackQuery):
        help_text = (
            "ℹ️ **Shadow Legends RPG - Help**\n\n"
            "**General Commands:**\n"
            "/start - Start the bot\n"
            "/lobby - Main game hub\n"
            "/profile - View your stats\n"
            "/inventory - View items\n"
            "/weapons - View weapons\n\n"
            "**Battle:**\n"
            "/duel @user - Challenge a player\n"
            "/boss - Fight a boss\n"
            "/dungeon - Enter a dungeon\n\n"
            "**Economy:**\n"
            "/shop - Browse items\n"
            "/daily - Claim daily reward\n"
            "/sell - Sell items\n\n"
            "**Progression:**\n"
            "/leaderboard - Top players\n"
            "/rank - Check your rank\n"
            "/season - Season info\n\n"
            "**Admin Only:**\n"
            "/admin - Admin panel\n"
            "/give - Give item to player\n"
            "/setlevel - Set player level\n"
            "/ban - Ban a player"
        )
        await callback_query.message.edit_text(
            help_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")]
            ])
        )

    async def find_match_handler(client: Client, callback_query: CallbackQuery):
        user = await user_repo.get(user_id)
        if not user:
            return

        msg = await callback_query.message.edit_text(
            "🔍 **Searching for opponent...**\n\n"
            "Looking for a worthy adversary...",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("❌ Cancel", callback_data="cancel_matchmaking")]
            ])
        )

        match = await matchmaking.find_match(user_id, user)

        if match:
            await callback_query.message.edit_text(
                f"✅ **Opponent Found!**\n\n"
                f"Match ID: `{match.match_id}`\n"
                f"Creating arena...",
            )
            from app.handlers.battle import start_battle
            await start_battle(client, callback_query.message, match, user)
        else:
            await callback_query.message.edit_text(
                "❌ No opponents found. Try again later.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Try Again", callback_data="find_match")],
                    [InlineKeyboardButton("◀️ Back", callback_data="back_lobby")],
                ])
            )

    async def cancel_matchmaking(client: Client, callback_query: CallbackQuery):
        await matchmaking.leave_queue(user_id)
        await callback_query.message.edit_text(
            "Matchmaking cancelled.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")]
            ])
        )

    async def show_bosses(client: Client, callback_query: CallbackQuery):
        from app.services.boss_service import BossService
        boss_service = BossService()
        bosses = await boss_service.get_available_bosses()

        text = "👹 **Available Bosses**\n\n"
        keyboard = []
        for boss in bosses:
            status = "🔴 Defeated" if not boss.is_alive else "🟢 Alive"
            text += f"**{boss.name}** [{boss.tier.upper()}] - {status}\n"
            text += f"HP: {boss.hp:,} | ATK: {boss.attack} | Lv. {boss.level}\n\n"
            keyboard.append([
                InlineKeyboardButton(
                    f"⚔️ Fight {boss.name}",
                    callback_data=f"fight_boss_{boss.boss_id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="back_lobby")])
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    async def show_dungeons(client: Client, callback_query: CallbackQuery):
        from app.services.dungeon_service import DungeonService
        dungeon_service = DungeonService()
        dungeons = await dungeon_service.get_available_dungeons()

        text = "🏰 **Available Dungeons**\n\n"
        keyboard = []
        for dungeon in dungeons:
            text += f"**{dungeon.name}** [{dungeon.difficulty.upper()}]\n"
            text += f"Type: {dungeon.dungeon_type} | Rooms: {dungeon.total_rooms}\n"
            text += f"Required Level: {dungeon.level_required}\n\n"
            keyboard.append([
                InlineKeyboardButton(
                    f"⚔️ Enter {dungeon.name}",
                    callback_data=f"dungeon_{dungeon.dungeon_id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="back_lobby")])
        await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    async def lobby_callback(client: Client, callback_query: CallbackQuery):
        await lobby_command(client, callback_query.message)
