from typing import Callable, Dict, Any, Awaitable, Union
from aiogram import BaseMiddleware, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ChatMemberStatus

from config import ADMIN_IDS
from utils import format_channel_display
from database.db import get_all_channels, has_join_request


Event = Union[Message, CallbackQuery]


def normalize_chat_id(channel_id: str):
    s = str(channel_id).strip()
    if s.startswith("@"):
        return s
    if s.startswith("-100") and s[4:].isdigit():
        return int(s)
    if s.startswith("-") and s[1:].isdigit():
        return int(s)
    return s


class ChannelCheckMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Event, Dict[str, Any]], Awaitable[Any]],
        event: Event,
        data: Dict[str, Any],
    ) -> Any:
        user_id = event.from_user.id

        # Admin bo‘lsa tekshirmaymiz
        if user_id in ADMIN_IDS:
            return await handler(event, data)

        bot: Bot = data["bot"]

        channels = await get_all_channels()  # [(channel_id, invite_link, is_private)]
        if not channels:
            return await handler(event, data)

        not_ok = []

        for raw_channel_id, invite_link, is_private in channels:
            chat_id = normalize_chat_id(raw_channel_id)

            # 1) Private kanal bo‘lsa: DB join_request bo‘lsa yetadi
            if is_private:
                if await has_join_request(user_id, str(raw_channel_id)):
                    continue
                # (private bo‘lsa get_chat_member ko‘pincha chat not found beradi, shuning uchun DB yetarli)
                not_ok.append((raw_channel_id, invite_link))
                continue

            # 2) Public kanal: get_chat_member bilan membership tekshiramiz
            try:
                member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
                if member.status in (
                    ChatMemberStatus.MEMBER,
                    ChatMemberStatus.ADMINISTRATOR,
                    ChatMemberStatus.CREATOR,
                ):
                    continue
            except Exception:
                pass

            not_ok.append((raw_channel_id, invite_link))

        if not not_ok:
            return await handler(event, data)

        # Fail bo‘lsa — tugmalar chiqaramiz
        kb = []
        for ch_id, link in not_ok:
            title = format_channel_display(ch_id, link)
            kb.append([InlineKeyboardButton(text=title, url=link)])
        kb.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_subscription")])

        text = (
            "⚠️ <b>Botdan foydalanish uchun kanallarga a'zo bo'ling!</b>\n\n"
            "🔒 Zayavkali kanal bo‘lsa — <b>join request yuboring</b>.\n"
            "Keyin <b>✅ Tekshirish</b> ni bosing."
        )

        if isinstance(event, Message):
            await event.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")
        else:
            await event.answer("❌ Hali ham barcha talab bajarilmadi!", show_alert=True)

        return None
