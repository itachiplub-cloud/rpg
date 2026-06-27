from pyrogram import Client, filters
from pyrogram.types import Message
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.middlewares.registration import RegistrationMiddleware
from app.utils.constants import RANK_ICONS

user_repo = UserRepository()
item_repo = ItemRepository()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("profile"))
    async def profile_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user_id = message.from_user.id
        target_id = user_id

        if message.reply_to_message:
            target_id = message.reply_to_message.from_user.id
        elif len(message.text.split()) > 1:
            try:
                target_id = int(message.text.split()[1])
            except ValueError:
                pass

        user = await user_repo.get(target_id)
        if not user:
            await message.reply("User not found.")
            return

        weapon = await item_repo.get_equipped_weapon(target_id)
        rank_icon = RANK_ICONS.get(user.arena_rank, "")

        weapon_text = weapon.name if weapon else "None"
        weapon_power = weapon.power if weapon else 0

        text = (
            f"👤 **{user.display_name}'s Profile**\n\n"
            f"━━━━━━━━━━━━━━\n"
            f"Level: {user.level} | XP: {user.xp}/{user.xp_to_next_level()}\n"
            f"Rank: {rank_icon} {user.arena_rank.upper()}\n"
            f"MMR: {user.mmr} | Streak: {user.win_streak}\n"
            f"Title: {user.title or 'None'}\n"
            f"━━━━━━━━━━━━━━\n\n"
            f"❤️ HP: {user.stats.hp}/{user.stats.max_hp}\n"
            f"⚔️ ATK: {user.stats.attack} | 🛡️ DEF: {user.stats.defense}\n"
            f"💨 SPD: {user.stats.speed} | 🍀 Luck: {user.stats.luck:.1f}%\n"
            f"🎯 Crit: {user.stats.crit_rate:.1f}% | 💥 Crit DMG: {user.stats.crit_damage:.1f}%\n"
            f"⚡ Energy: {user.stats.energy}/{user.stats.max_energy}\n"
            f"━━━━━━━━━━━━━━\n"
            f"🗡️ {weapon_text} (+{weapon_power} power)\n"
            f"━━━━━━━━━━━━━━\n"
            f"💰 {user.orbs:,} 💠 | {user.gems:,} 💎\n"
            f"━━━━━━━━━━━━━━\n"
            f"⚔️ PvP: {user.wins}W / {user.losses}L ({user.total_matches} total)\n"
            f"👹 Boss Kills: {user.boss_kills}\n"
            f"🏰 Dungeon Clears: {user.dungeon_clears}\n"
        )

        await message.reply(text)

    @app.on_message(filters.command("rank"))
    async def rank_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user = await user_repo.get(message.from_user.id)
        if not user:
            return

        from app.services.season_service import SeasonService
        season_service = SeasonService()

        pvp_rank = await season_service.get_user_rank(user.user_id, "pvp")
        level_rank = await season_service.get_user_rank(user.user_id, "level")
        wins_rank = await season_service.get_user_rank(user.user_id, "wins")

        text = (
            f"🏆 **Rankings**\n\n"
            f"PvP Rank: #{pvp_rank.rank if pvp_rank else 'Unranked'}\n"
            f"Level Rank: #{level_rank.rank if level_rank else 'Unranked'}\n"
            f"Wins Rank: #{wins_rank.rank if wins_rank else 'Unranked'}\n"
        )
        await message.reply(text)

    @app.on_message(filters.command("stats"))
    async def stats_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user = await user_repo.get(message.from_user.id)
        if not user:
            return

        text = (
            f"📊 **Detailed Stats**\n\n"
            f"**Combat:**\n"
            f"Total Damage Dealt: {user.total_damage_dealt:,}\n"
            f"Total Damage Taken: {user.total_damage_taken:,}\n"
            f"Critical Hits: {user.total_critical_hits}\n"
            f"Boss Damage: {user.total_boss_damage:,}\n\n"
            f"**PvP:**\n"
            f"Matches: {user.total_matches}\n"
            f"Wins: {user.wins} ({user.wins/max(user.total_matches,1)*100:.1f}%)\n"
            f"Best Win Streak: {user.best_win_streak}\n\n"
            f"**PvE:**\n"
            f"Dungeons: {user.total_dungeons}\n"
            f"Boss Fights: {user.total_boss_fights}\n"
            f"Dungeon Clears: {user.dungeon_clears}\n"
        )
        await message.reply(text)

    @app.on_message(filters.command("inventory"))
    async def inventory_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user_id = message.from_user.id
        inventory = await item_repo.get_inventory(user_id)

        if not inventory:
            await message.reply("Your inventory is empty!")
            return

        text = "🎒 **Inventory**\n\n"
        total = 0
        for inv_item in inventory:
            item = await item_repo.get_item(inv_item.item_id)
            if item:
                text += f"• {item.name} x{inv_item.quantity}\n"
                total += 1

        text += f"\nTotal items: {total}"
        await message.reply(text)

    @app.on_message(filters.command("weapons"))
    async def weapons_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        user_id = message.from_user.id
        weapons = await item_repo.get_user_weapons(user_id)

        if not weapons:
            await message.reply("You have no weapons! Get one from the shop or from battles.")
            return

        text = "🗡️ **Your Weapons**\n\n"
        for wpn in weapons:
            equipped = "✅ " if wpn.equipped else ""
            text += (
                f"{equipped}**{wpn.name}** [{wpn.rarity.upper()}]\n"
                f"  DMG: {wpn.damage} | Crit: {wpn.crit_rate_bonus:.1f}%\n"
                f"  Upgrade: +{wpn.upgrade_level} | Power: {wpn.power}\n\n"
            )

        await message.reply(text)
