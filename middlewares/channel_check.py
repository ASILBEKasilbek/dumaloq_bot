from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ChatMemberStatus

from database import get_all_required_channels
from config import ADMIN_IDS


class ChannelCheckMiddleware(BaseMiddleware):
    
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        
        if event.from_user.id in ADMIN_IDS:
            return await handler(event, data)
        
        if isinstance(event, CallbackQuery) and event.data == "check_subscription":
            return await handler(event, data)
        
        channels = await get_all_required_channels()
        
        if not channels:
            return await handler(event, data)
        
        bot: Bot = data["bot"]
        user_id = event.from_user.id
        
        not_subscribed = []
        
        for channel_id, invite_link in channels:
            try:
                member = await bot.get_chat_member(
                    chat_id=channel_id,
                    user_id=user_id
                )
                
                if member.status not in [
                    ChatMemberStatus.MEMBER,
                    ChatMemberStatus.ADMINISTRATOR,
                    ChatMemberStatus.CREATOR
                ]:
                    not_subscribed.append((channel_id, invite_link))
                
            except Exception:
                pass
        
        if not not_subscribed:
            return await handler(event, data)
        
        from utils import format_channel_display
        
        keyboard = []
        
        for channel_id, invite_link in not_subscribed:
            display = format_channel_display(channel_id, invite_link)
            keyboard.append([
                InlineKeyboardButton(text=display, url=invite_link)
            ])
        
        keyboard.append([
            InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_subscription")
        ])
        
        warning_text = (
            "⚠️ <b>Botdan foydalanish uchun quyidagi kanallarga a'zo bo'ling!</b>\n\n"
            f"A'zo bo'lmagan kanallar: <b>{len(not_subscribed)}</b> ta\n\n"
            "Barcha kanallarga a'zo bo'lgach, \"✅ Tekshirish\" tugmasini bosing."
        )
        
        if isinstance(event, Message):
            await event.answer(
                warning_text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
                parse_mode="HTML"
            )
        elif isinstance(event, CallbackQuery):
            await event.answer(
                "⚠️ Avval barcha kanallarga a'zo bo'ling!",
                show_alert=True
            )
        
        return None
