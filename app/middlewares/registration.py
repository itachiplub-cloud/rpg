from pyrogram import Client
from pyrogram.types import Message
from app.repositories.user_repo import UserRepository


class RegistrationMiddleware:
    def __init__(self):
        self.user_repo = UserRepository()

    async def ensure_registered(self, client: Client, message: Message) -> bool:
        user_id = message.from_user.id if message.from_user else None
        if not user_id:
            return False

        user = await self.user_repo.get(user_id)
        if user and user.is_banned:
            await message.reply("You are banned from Shadow Legends RPG.")
            return False

        if not user:
            user = await self.user_repo.create(
                user_id=user_id,
                username=message.from_user.username or "",
                first_name=message.from_user.first_name or "",
                last_name=message.from_user.last_name or "",
            )
            await message.reply(
                "Welcome to **Shadow Legends RPG**!\n\n"
                "Your adventure begins now. Use /lobby to enter the main hub.\n"
                "Use /help to see all commands."
            )

        return True
