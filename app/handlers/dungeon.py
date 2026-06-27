from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.services.dungeon_service import DungeonService
from app.services.cooldown_service import CooldownService
from app.middlewares.registration import RegistrationMiddleware
from app.handlers.errors import handle_error

user_repo = UserRepository()
item_repo = ItemRepository()
dungeon_service = DungeonService()
cooldown_service = CooldownService()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("dungeon"))
    async def dungeon_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        dungeons = await dungeon_service.get_available_dungeons()
        text = "🏰 **Dungeons**\n\n"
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

        keyboard.append([InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")])
        await message.reply(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def enter_dungeon_callback(client: Client, callback_query: CallbackQuery, dungeon_id: str):
    user_id = callback_query.from_user.id
    user = await user_repo.get(user_id)
    if not user:
        await callback_query.answer("User not found", show_alert=True)
        return

    cooldown = await cooldown_service.get_cooldown(user_id, "dungeon")
    if cooldown:
        await callback_query.answer(f"Cooldown: {cooldown}s remaining", show_alert=True)
        return

    weapon = await item_repo.get_equipped_weapon(user_id)
    result = await dungeon_service.enter_dungeon(user, dungeon_id, weapon)

    if not result.get("success"):
        await callback_query.answer(result.get("message", "Error"), show_alert=True)
        return

    await cooldown_service.set_cooldown(user_id, "dungeon", 60)

    text = f"🏰 **Dungeon Result: {result['dungeon'].name}**\n\n"

    for i, room_result in enumerate(result.get("results", []), 1):
        icon = "✅" if room_result["won"] else "❌"
        room = room_result["room"]
        text += f"{icon} Room {i}: {room.name}\n"
        text += f"   Damage: {room_result['damage_dealt']} | Turns: {room_result['turns']}\n"

    drop_text = ""
    for item in result.get("dropped_items", []):
        drop_text += f"🎁 {item.name} [{item.rarity.upper()}]\n"

    text += (
        f"\n━━━━━━━━━━━━━━\n"
        f"Total Damage: {result['total_damage']:,}\n"
        f"+{result['total_xp']} ⭐ XP\n"
        f"+{result['total_orbs']} 💠 Orbs\n"
    )

    if drop_text:
        text += f"\n**Drops:**\n{drop_text}"

    if not result["won"]:
        text += "\n💀 You were defeated! Try again."

    await callback_query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⚔️ Enter Again", callback_data=f"dungeon_{dungeon_id}")],
            [InlineKeyboardButton("◀️ Back", callback_data="dungeons")],
        ])
    )
