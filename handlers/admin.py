from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.enums import ParseMode

from config import ADMIN_IDS
from database import (
    count_stats, 
    get_setting, 
    set_setting, 
    get_all_users,
    add_required_channel,
    remove_required_channel,
    get_all_required_channels,
    get_detailed_stats,
)
from keyboards import (
    get_admin_keyboard,
    get_main_keyboard,
    get_admin_menu_keyboard,
    get_admin_stats_keyboard,
    get_admin_settings_keyboard,
    get_admin_broadcast_keyboard,
)
from utils import parse_channel_input, format_channel_display

router = Router()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.message(Command("admin"))
async def admin_enter(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔️ Sizda admin huquqi yo'q.")
        return
    
    await message.answer(
        "👨‍💼 <b>Admin Panel</b>\n\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=get_admin_menu_keyboard(),
        parse_mode=ParseMode.HTML
    )


@router.message(F.text == "⬅️ Chiqish")
async def admin_exit(message: Message):
    if is_admin(message.from_user.id):
        await message.answer(
            "👋 Asosiy menyuga qaytdingiz.",
            reply_markup=get_main_keyboard()
        )


@router.callback_query(F.data == "admin:menu")
async def admin_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await call.message.edit_text(
        "👨‍💼 <b>Admin Panel</b>\n\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=get_admin_menu_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "admin:close")
async def admin_close(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await call.message.delete()
    await call.answer()


@router.callback_query(F.data == "admin:stats")
async def admin_stats(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    stats = await get_detailed_stats()
    dl = await get_setting("daily_limit", "5")
    
    text = (
        "📊 <b>Bot Statistikasi</b>\n\n"
        "<b>Statistika</b>\n"
        f"• Obunachilar soni: {stats['total_subscribers']:,} ta\n"
        f"• Faol obunachilar: {stats['active_subscribers']:,} ta\n"
        f"• Tark etganlar: {stats['blocked_users']:,} ta\n\n"
        "<b>Obunachilar qo'shilishi</b>\n"
        f"• Oxirgi 24 soat: +{stats['new_24h']:,} obunachi\n"
        f"• Oxirgi 7 kun: +{stats['new_7d']:,} obunachi\n"
        f"• Oxirgi 30 kun: +{stats['new_30d']:,} obunachi\n\n"
        "<b>Faollik</b>\n"
        f"• Oxirgi 24 soatda faol: {stats['active_24h']:,} ta\n"
        f"• Oxirgi 7 kun faol: {stats['active_7d']:,} ta\n"
        f"• Oxirgi 30 kun faol: {stats['active_30d']:,} ta\n\n"
        "<b>Qo'shimcha</b>\n"
        f"• Saqlangan videolar: {stats['saved_videos']:,} ta\n"
        f"• Jami konvertlar: {stats['total_conversions']:,} ta\n"
        f"• Kunlik limit: {dl}"
    )
    
    await call.message.edit_text(
        text,
        reply_markup=get_admin_stats_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "admin:settings")
async def admin_settings(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await call.message.edit_text(
        "⚙️ <b>Sozlamalar</b>\n\n"
        "Kerakli bo'limni tanlang:",
        reply_markup=get_admin_settings_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "admin:set_limit")
async def admin_set_limit_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    current = await get_setting("daily_limit", "5")
    
    await set_setting("admin_waiting", f"set_limit:{call.from_user.id}")
    
    await call.message.answer(
        f"⚙️ <b>Kunlik Limit Sozlash</b>\n\n"
        f"Hozirgi limit: <b>{current}</b>\n\n"
        "Yangi limit raqamini yuboring (masalan: 10)\n"
        "Cheksiz uchun: 999\n\n"
        "Bekor qilish: /cancel",
        reply_markup=get_admin_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "admin:set_channel")
async def admin_set_channel_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    
    channels = await get_all_required_channels()
    
    keyboard = []
    
    for channel_id, invite_link in channels:
        display = format_channel_display(channel_id, invite_link)
        keyboard.append([
            InlineKeyboardButton(
                text=display,
                callback_data=f"del_channel:{channel_id}"
            )
        ])
    
    keyboard.append([
        InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="admin:add_channel")
    ])
    
    keyboard.append([
        InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin:settings")
    ])
    
    text = "📌 <b>Majburiy Kanallar</b>\n\n"
    if channels:
        text += f"Jami: <b>{len(channels)}</b> ta kanal\n\n"
        text += "Kanalni o'chirish uchun ustiga bosing"
    else:
        text += "⚠️ Hech qanday kanal sozlanmagan"
    
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data.startswith("del_channel:"))
async def delete_channel_confirm(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    channel_id = call.data.replace("del_channel:", "")
    
    ok = await remove_required_channel(channel_id)
    
    if ok:
        await call.answer("✅ Kanal o'chirildi!", show_alert=True)
    else:
        await call.answer("❌ Xatolik", show_alert=True)
    
    await admin_set_channel_menu(call)


@router.callback_query(F.data == "admin:add_channel")
async def add_channel(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await set_setting("admin_waiting", f"add_channel:{call.from_user.id}")
    
    await call.message.answer(
        "📝 <b>Kanal qo'shish</b>\n\n"
        "Quyidagi formatlardan birini yuboring:\n\n"
        "• <code>@username</code>\n"
        "• <code>https://t.me/username</code>\n"
        "• <code>https://t.me/+ABC123</code> (zayavkali)\n"
        "• <code>-100123456789</code> (kanal ID)\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.HTML,
        reply_markup=get_admin_keyboard()
    )
    await call.answer()
    await call.answer()


@router.callback_query(F.data == "admin:remove_channel")
async def remove_channel(call: CallbackQuery):
    await call.answer("❌ Eski funksiya", show_alert=True)


@router.message(F.text, lambda msg: msg.from_user.id in ADMIN_IDS)
async def process_admin_input(message: Message):
    marker = await get_setting("admin_waiting", "")
    
    if not marker or str(message.from_user.id) not in marker:
        return
    
    if message.text == "/cancel":
        await set_setting("admin_waiting", "")
        await message.answer("❌ Bekor qilindi", reply_markup=get_main_keyboard())
        return
    
    if marker.startswith("set_limit:"):
        text = message.text.strip()
        if not text.isdigit():
            await message.answer("⚠️ Faqat raqam kiriting!")
            return
        
        limit = int(text)
        if limit < 0 or limit > 9999:
            await message.answer("⚠️ Limit 0 dan 9999 gacha bo'lishi kerak!")
            return
        
        await set_setting("daily_limit", str(limit))
        await set_setting("admin_waiting", "")
        
        await message.answer(
            f"✅ <b>Kunlik limit {limit} ga o'rnatildi!</b>",
            reply_markup=get_main_keyboard(),
            parse_mode=ParseMode.HTML
        )
    
    elif marker.startswith("add_channel:"):
        channel_id, invite_link = parse_channel_input(message.text)
        
        if not channel_id or not invite_link:
            await message.answer(
                "❌ Noto'g'ri format!\n\n"
                "Quyidagilardan birini yuboring:\n\n"
                "• <code>@username</code>\n"
                "• <code>https://t.me/username</code>\n"
                "• <code>https://t.me/+ABC123</code> (zayavkali)\n"
                "• <code>-100123456789</code> (kanal ID)\n\n"
                "Bekor qilish: /cancel",
                parse_mode=ParseMode.HTML
            )
            return
        
        ok = await add_required_channel(channel_id, invite_link)
        
        if not ok:
            await message.answer("⚠️ Bu kanal allaqachon qo'shilgan!")
            return
        
        await set_setting("admin_waiting", "")
        
        display = format_channel_display(channel_id, invite_link)
        
        # Determine channel type for better display
        if "/+" in invite_link or "/joinchat/" in invite_link:
            channel_type = "🔒 Zayavkali Kanal"
        elif channel_id.startswith("@"):
            channel_type = "📢 Ommaviy Kanal"
        elif channel_id.startswith("-100"):
            channel_type = "🆔 Kanal ID"
        else:
            channel_type = "📢 Kanal"
        
        await message.answer(
            f"✅ <b>Kanal qo'shildi!</b>\n\n"
            f"<b>Turi:</b> {channel_type}\n"
            f"<b>Ma'lumot:</b> {display}\n"
            f"<b>Link:</b> <code>{invite_link}</code>\n\n"
            f"<b>Kanal ID:</b> <code>{channel_id}</code>",
            reply_markup=get_main_keyboard(),
            parse_mode=ParseMode.HTML
        )
    
    elif marker.startswith("broadcast:"):
        await set_setting("admin_waiting", "")
        bot = message.bot
        users = await get_all_users()
        
        sent = 0
        for uid in users:
            try:
                await bot.send_message(uid, message.text)
                sent += 1
            except Exception:
                pass
        
        await message.answer(
            f"✅ Yuborildi: {sent}/{len(users)}",
            reply_markup=get_main_keyboard()
        )
    
    elif marker.startswith("broadcast_forward:"):
        await set_setting("admin_waiting", "")
        
        if not message.reply_to_message:
            await message.answer("⚠️ Xabarga reply qiling!", reply_markup=get_main_keyboard())
            return
        
        bot = message.bot
        src_chat = message.chat.id
        src_msg_id = message.reply_to_message.message_id
        users = await get_all_users()
        sent = 0
        
        status_msg = await message.answer("⏳ Yuborilmoqda...")
        
        for uid in users:
            try:
                await bot.copy_message(
                    chat_id=uid,
                    from_chat_id=src_chat,
                    message_id=src_msg_id
                )
                sent += 1
            except Exception:
                pass
        
        await status_msg.edit_text(f"✅ Yuborildi: {sent}/{len(users)}")


@router.callback_query(F.data == "admin:broadcast")
async def admin_broadcast_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await call.message.edit_text(
        "📣 <b>Xabar Yuborish</b>\n\n"
        "Turini tanlang:",
        reply_markup=get_admin_broadcast_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "broadcast:text")
async def broadcast_text(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await set_setting("admin_waiting", f"broadcast:{call.from_user.id}")
    
    await call.message.answer(
        "📝 <b>Xabar matnini yuboring:</b>\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.HTML,
        reply_markup=get_admin_keyboard()
    )
    await call.answer()


@router.callback_query(F.data == "broadcast:forward")
async def broadcast_forward_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return
    
    await set_setting("admin_waiting", f"broadcast_forward:{call.from_user.id}")
    
    await call.message.answer(
        "↗️ <b>Forward xabar yuborish:</b>\n\n"
        "Yubormoqchi bo'lgan xabaringizga reply qiling.\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.HTML,
        reply_markup=get_admin_keyboard()
    )
    await call.answer()
