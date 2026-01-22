from aiogram import Router, F, Bot
from aiogram.types import Message

from config import GUIDE_CHANNEL, GUIDE_MESSAGE_ID

router = Router()


@router.message(F.text == "✍️ Qo'llanma")
async def send_guide(message: Message, bot: Bot):
    try:
        await bot.copy_message(
            chat_id=message.chat.id,
            from_chat_id=f"@{GUIDE_CHANNEL}",
            message_id=GUIDE_MESSAGE_ID
        )
    except Exception as e:
        await message.answer(
            "❌ Qo'llanma videosini yubora olmadim.\n\n"
            "Iltimos admin bilan bog'laning."
        )
