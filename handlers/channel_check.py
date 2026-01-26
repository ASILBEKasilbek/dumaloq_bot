from aiogram import Router, F
from aiogram.types import CallbackQuery, ChatJoinRequest
from aiogram.enums import ChatMemberStatus

from database.db import add_join_request, has_join_request, get_all_required_channels
from keyboards import get_main_keyboard

router = Router()


def normalize_chat_id(channel_id: str):
    if channel_id.startswith("@"):
        return channel_id
    if channel_id.startswith("-100") and channel_id[4:].isdigit():
        return int(channel_id)
    if channel_id.startswith("-") and channel_id[1:].isdigit():
        return int(channel_id)
    return channel_id


@router.callback_query(F.data == "check_subscription")
async def check_subscription_callback(call: CallbackQuery):
    bot = call.bot
    user_id = call.from_user.id

    channels = await get_all_required_channels()
    not_ok = []

    for raw_channel_id, invite_link in channels:
        is_private = ("/+" in invite_link) or ("joinchat/" in invite_link)
        chat_id = normalize_chat_id(raw_channel_id)

        # 1) Zayavka (join request) DB tekshiruv
        if is_private and await has_join_request(user_id, str(raw_channel_id)):
            continue

        # 2) A'zolik tekshirish
        try:
            member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)

            if member.status in (
                ChatMemberStatus.MEMBER,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.CREATOR
            ):
                continue

        except Exception:
            # get_chat_member ishlamasa ham (masalan private kanal),
            # join request DB bo'lsa o'tkazamiz, bo'lmasa not_ok
            if is_private and await has_join_request(user_id, str(raw_channel_id)):
                continue

        not_ok.append((raw_channel_id, invite_link))

    if not not_ok:
        # eski "kanalga a'zo bo'ling" xabarini o'chirishga urinamiz
        try:
            await call.message.delete()
        except Exception:
            pass

        # 1) Alert
        await call.answer("✅ Tasdiqlandi! Botdan foydalanishingiz mumkin.", show_alert=True)

        # 2) Asosiy menyu + tushuntirish
        await call.message.answer(
            "🎉 Assalomu alaykum!\n\n"
            "🎥 Video yuboring — men uni kerakli formatga aylantirib beraman.\n\n"
            "📌 <b>Qanday ishlaydi:</b>\n"
            "• Dumaloq video → To'rtburchak video\n"
            "• Oddiy video → Dumaloq video\n\n",
            reply_markup=get_main_keyboard(),
            parse_mode="HTML"
        )
        return

    await call.answer("❌ Hali ham barcha talab bajarilmadi!", show_alert=True)


@router.chat_join_request()
async def on_join_request(req: ChatJoinRequest):
    await add_join_request(req.from_user.id, str(req.chat.id))
