from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from app.services.shop_service import ShopService
from app.middlewares.registration import RegistrationMiddleware
from app.repositories.user_repo import UserRepository

shop_service = ShopService()
user_repo = UserRepository()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("shop"))
    async def shop_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        shop = await shop_service.get_shop()
        text = "🏪 **Shop**\n\n"
        keyboard = []

        for item in shop.items[:10]:
            discount_text = f" (-{int(item.discount*100)}% OFF)" if item.discount > 0 else ""
            text += (
                f"**{item.name}** [{item.rarity.upper()}]\n"
                f"Price: {item.price_amount} 💠{discount_text}\n"
                f"Lv. Required: {item.level_required}\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"Buy {item.name} ({item.price_amount}💠)",
                    callback_data=f"buy_{item.item_id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("◀️ Back to Lobby", callback_data="back_lobby")])

        await message.reply(text, reply_markup=InlineKeyboardMarkup(keyboard))

    @app.on_message(filters.command("sell"))
    async def sell_command(client: Client, message: Message):
        registered = await register.ensure_registered(client, message)
        if not registered:
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /sell item_id [quantity]")
            return

        item_id = args[1]
        quantity = int(args[2]) if len(args) > 2 else 1

        user_id = message.from_user.id
        from app.services.inventory_service import InventoryService
        inv_service = InventoryService()

        result = await inv_service.sell_item(user_id, item_id, quantity)
        if result > 0:
            await message.reply(f"Sold {quantity}x {item_id} for {result} 💠 Orbs!")
        else:
            await message.reply("Failed to sell item. Check if you have enough.")
