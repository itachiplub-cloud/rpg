import traceback
import logging
from pyrogram import Client
from pyrogram.types import Message

logger = logging.getLogger(__name__)


async def handle_error(client: Client, message: Message, error: Exception):
    logger.error(f"Error handling message: {error}\n{traceback.format_exc()}")
    try:
        await message.reply(
            "An unexpected error occurred. Please try again later.",
        )
    except Exception:
        pass
