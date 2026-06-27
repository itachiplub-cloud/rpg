from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.services.boss_service import BossService
from app.services.cooldown_service import CooldownService
from app.middlewares.registration import RegistrationMiddleware
from app.handlers.errors import handle_error

user_repo = UserRepository()
item_repo = ItemRepository()
boss_service = BossService()
cooldown_service = CooldownService()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("boss"))
    async def boss_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        bosses = await boss_service.get_available_bosses()
        text = "👹 **Bosses**\n\n"
        keyboard = []

        for boss in bosses:
            if boss.is_alive:
                status = "🟢 Alive"
            else:
                status = "🔴 Defeated"
            text += f"**{boss.name}** [{boss.tier.upper()}] - {status}\n"
            text += f"HP: {boss.hp:,} | ATK: {boss.attack} | Lv. {boss.level}\n\n"
            keyboard.append([
                InlineKeyboardButton(
                    f"⚔️ Fight {boss.name}",
                    callback_data=f"fight_boss_{boss.boss_id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")])
        await message.reply(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def fight_boss_callback(client: Client, callback_query: CallbackQuery, boss_id: str):
    user_id = callback_query.from_user.id
    user = await user_repo.get(user_id)
    if not user:
        await callback_query.answer("User not found", show_alert=True)
        return

    cooldown = await cooldown_service.get_cooldown(user_id, "boss")
    if cooldown:
        await callback_query.answer(f"Cooldown: {cooldown}s remaining", show_alert=True)
        return

    weapon = await item_repo.get_equipped_weapon(user_id)
    result = await boss_service.fight_boss(user, boss_id, weapon)

    if not result.get("success"):
        await callback_query.answer(result.get("message", "Error"), show_alert=True)
        return

    await cooldown_service.set_cooldown(user_id, "boss", 60)

    won = result["won"]
    boss = result["boss"]
    action_log = result.get("action_log", [])

    log_text = "\n".join(action_log[-8:])
    drop_text = ""
    if result.get("dropped_item"):
        item = result["dropped_item"]
        drop_text = f"\n🎁 **Drop:** {item.name} [{item.rarity.upper()}]"

    if won:
        text = (
            f"🎉 **Victory!**\n\n"
            f"Defeated **{boss.name}**\n"
            f"━━━━━━━━━━━━━━\n"
            f"{log_text}\n"
            f"━━━━━━━━━━━━━━\n"
            f"⚔️ Your Damage: {result['player_damage']:,}\n"
            f"💥 Critical Hits: {result['crits']}\n"
            f"Turns: {result['turns']}\n"
            f"━━━━━━━━━━━━━━\n"
            f"Rewards:\n"
            f"+{result['xp_reward']} ⭐ XP\n"
            f"+{result['orb_reward']} 💠 Orbs"
            f"{drop_text}"
        )
    else:
        text = (
            f"💀 **Defeated!**\n\n"
            f"Fought **{boss.name}**\n"
            f"━━━━━━━━━━━━━━\n"
            f"{log_text}\n"
            f"━━━━━━━━━━━━━━\n"
            f"Your Damage: {result['player_damage']:,}\n"
            f"Turns: {result['turns']}\n\n"
            f"Train harder and try again!"
        )

    await callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⚔️ Fight Again", callback_data=f"fight_boss_{boss_id}")],
            [InlineKeyboardButton("◀️ Back", callback_data="bosses")],
        ])
    )
