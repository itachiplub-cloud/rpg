from pyrogram import Client, filters
from pyrogram.types import Message
from app.config import Config
from app.repositories.user_repo import UserRepository
from app.services.admin_service import AdminService
from app.models.enums import AdminLevel
from app.middlewares.registration import RegistrationMiddleware

user_repo = UserRepository()
admin_service = AdminService()
register = RegistrationMiddleware()


def register_handlers(app: Client):
    @app.on_message(filters.command("admin"))
    async def admin_panel(client: Client, message: Message):
        user_id = message.from_user.id
        if not Config.is_admin(user_id):
            await message.reply("❌ You do not have admin permissions.")
            return

        level = "Owner" if Config.is_owner(user_id) else \
                "Super Admin" if Config.is_super_admin(user_id) else \
                "Admin" if Config.is_admin(user_id) else "Moderator"

        await message.reply(
            f"🔧 **Admin Panel**\n\n"
            f"Your Level: {level}\n\n"
            f"**Commands:**\n"
            f"/give @user item_id qty - Give item\n"
            f"/giveweapon @user rarity - Give weapon\n"
            f"/setlevel @user level - Set level\n"
            f"/setrank @user rank - Set rank\n"
            f"/setorbs @user amount - Set orbs\n"
            f"/sethp @user hp - Set HP\n"
            f"/setenergy @user energy - Set energy\n"
            f"/setluck @user luck% - Set luck\n"
            f"/reset @user - Reset player\n"
            f"/ban @user - Ban player\n"
            f"/unban @user - Unban player\n"
            f"/announce text - Global announcement\n"
            f"/spawnboss boss_id - Spawn boss\n"
            f"/reloadshop - Refresh shop\n\n"
            f"**Owner Only:**\n"
            f"/addadmin user_id - Add admin\n"
            f"/removeadmin user_id - Remove admin"
        )

    @app.on_message(filters.command("give") & filters.reply)
    async def give_item(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /give item_id [quantity]")
            return

        item_id = args[1]
        quantity = int(args[2]) if len(args) > 2 else 1
        target_id = message.reply_to_message.from_user.id

        result = await admin_service.give_item(target_id, item_id, quantity)
        await message.reply(result["message"])

    @app.on_message(filters.command("setlevel"))
    async def set_level(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /setlevel user_id level")
            return

        try:
            target_id = int(args[1])
            level = int(args[2])
            result = await admin_service.set_level(target_id, level)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("setorbs"))
    async def set_orbs(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /setorbs user_id amount")
            return

        try:
            target_id = int(args[1])
            amount = int(args[2])
            result = await admin_service.set_orbs(target_id, amount)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("setluck"))
    async def set_luck(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /setluck user_id luck_percent")
            return

        try:
            target_id = int(args[1])
            luck = float(args[2])
            result = await admin_service.set_luck(target_id, luck)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("sethp"))
    async def set_hp(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /sethp user_id hp")
            return

        try:
            target_id = int(args[1])
            hp = int(args[2])
            result = await admin_service.set_hp(target_id, hp)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("setenergy"))
    async def set_energy(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /setenergy user_id energy")
            return

        try:
            target_id = int(args[1])
            energy = int(args[2])
            result = await admin_service.set_energy(target_id, energy)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("setrank"))
    async def set_rank(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /setrank user_id rank")
            return

        try:
            target_id = int(args[1])
            rank = args[2]
            result = await admin_service.set_rank(target_id, rank)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("reset"))
    async def reset_player(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /reset user_id")
            return

        try:
            target_id = int(args[1])
            result = await admin_service.reset_player(target_id)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("ban"))
    async def ban_player(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /ban user_id")
            return

        try:
            target_id = int(args[1])
            result = await admin_service.ban_user(target_id)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("unban"))
    async def unban_player(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /unban user_id")
            return

        try:
            target_id = int(args[1])
            result = await admin_service.unban_user(target_id)
            await message.reply(result["message"])
        except ValueError:
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("giveweapon"))
    async def give_weapon(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 3:
            await message.reply("Usage: /giveweapon user_id rarity")
            return

        try:
            target_id = int(args[1])
            rarity = args[2]
            result = await admin_service.give_weapon(target_id, rarity)
            await message.reply(result["message"])
        except (ValueError, IndexError):
            await message.reply("Invalid arguments")

    @app.on_message(filters.command("announce"))
    async def announce(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        text = message.text.replace("/announce", "", 1).strip()
        if not text:
            await message.reply("Usage: /announce message")
            return

        users = await user_repo.get_all_users()
        sent = 0
        for user in users[:100]:
            try:
                await client.send_message(user.user_id, f"📢 **Announcement**\n\n{text}")
                sent += 1
            except Exception:
                continue

        await message.reply(f"Announcement sent to {sent} users")

    @app.on_message(filters.command("spawnboss"))
    async def spawn_boss(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        from app.repositories.boss_repo import BossRepository
        boss_repo = BossRepository()

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /spawnboss boss_id")
            return

        boss_id = args[1]
        result = await boss_repo.respawn_boss(boss_id)
        await message.reply(f"Boss {boss_id} respawned!" if result else "Boss not found")

    @app.on_message(filters.command("reloadshop"))
    async def reload_shop(client: Client, message: Message):
        if not Config.is_admin(message.from_user.id):
            return

        from app.services.shop_service import ShopService
        shop_service = ShopService()
        result = await shop_service.refresh_shop()
        await message.reply("Shop refreshed!" if result else "Failed to refresh shop")

    @app.on_message(filters.command("addadmin"))
    async def add_admin(client: Client, message: Message):
        if not Config.is_owner(message.from_user.id):
            await message.reply("Only the owner can add admins.")
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /addadmin user_id")
            return

        try:
            target_id = int(args[1])
            Config.ADMIN_IDS.append(target_id)
            await message.reply(f"Added {target_id} as admin")
        except ValueError:
            await message.reply("Invalid user ID")

    @app.on_message(filters.command("removeadmin"))
    async def remove_admin(client: Client, message: Message):
        if not Config.is_owner(message.from_user.id):
            await message.reply("Only the owner can remove admins.")
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: /removeadmin user_id")
            return

        try:
            target_id = int(args[1])
            Config.ADMIN_IDS = [aid for aid in Config.ADMIN_IDS if aid != target_id]
            await message.reply(f"Removed {target_id} from admins")
        except ValueError:
            await message.reply("Invalid user ID")
