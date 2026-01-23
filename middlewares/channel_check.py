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
        
        # Allow admins to bypass channel check
        if event.from_user.id in ADMIN_IDS:
            return await handler(event, data)
        
        # Allow check_subscription callback to proceed
        if isinstance(event, CallbackQuery) and event.data == "check_subscription":
            return await handler(event, data)
        
        channels = await get_all_required_channels()
        
        if not channels:
            return await handler(event, data)
        
        bot: Bot = data["bot"]
        user_id = event.from_user.id
        
        not_subscribed = []
        
        for channel_id, invite_link in channels:
            is_private_invite = "/+" in invite_link or "/joinchat/" in invite_link
            
            try:
                # Try to get chat member status
                member = await bot.get_chat_member(
                    chat_id=channel_id,
                    user_id=user_id
                )
                
                # Check if user is subscribed or has requested to join
                # For private channels, ChatMemberStatus.LEFT means no join request sent
                # ChatMemberStatus.RESTRICTED can mean join request pending
                if member.status in [
                    ChatMemberStatus.MEMBER,
                    ChatMemberStatus.ADMINISTRATOR,
                    ChatMemberStatus.CREATOR
                ]:
                    # User is a full member
                    continue
                elif member.status == ChatMemberStatus.RESTRICTED and is_private_invite:
                    # For private channels with join requests, RESTRICTED is acceptable
                    # This means user has sent join request
                    continue
                else:
                    # User is not subscribed or hasn't sent join request
                    not_subscribed.append((channel_id, invite_link))
                
            except Exception as e:
                # If we can't check status, assume not subscribed
                # This handles cases where channel doesn't exist or bot has no access
                not_subscribed.append((channel_id, invite_link))
        
        if not not_subscribed:
            return await handler(event, data)
        
        from utils import format_channel_display
        
        keyboard = []
        
        for channel_id, invite_link in not_subscribed:
            display = format_channel_display(channel_id, invite_link)
            
            # Check if it's a private/invite link
            if "/+" in invite_link or "/joinchat/" in invite_link:
                button_text = f"📨 {display} (Zayavka yuborish)"
            else:
                button_text = f"📢 {display}"
            
            keyboard.append([
                InlineKeyboardButton(text=button_text, url=invite_link)
            ])
        
        keyboard.append([
            InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_subscription")
        ])
        
        warning_text = (
            "⚠️ <b>Botdan foydalanish uchun quyidagi kanallarga a'zo bo'ling!</b>\n\n"
            f"A'zo bo'lmagan kanallar: <b>{len(not_subscribed)}</b> ta\n\n"
            "📌 <b>Muhim:</b>\n"
            "• Oddiy kanallarga - obuna bo'ling\n"
            "• Zayavkali kanallarga - qo'shilish so'rovi yuboring\n\n"
            "Barcha talablarni bajarib bo'lgach, \"✅ Tekshirish\" tugmasini bosing."
        )
        
        if isinstance(event, Message):
            await event.answer(
                warning_text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
                parse_mode="HTML"
            )
        elif isinstance(event, CallbackQuery):
            await event.answer(
                "⚠️ Avval barcha kanallarga a'zo bo'ling yoki zayavka yuboring!",
                show_alert=True
            )
        
        return None
