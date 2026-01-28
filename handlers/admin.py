from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.enums import ParseMode
from utils import parse_channel_input, format_channel_display
from config import ADMIN_IDS
    
import asyncio

from database import (
    count_stats, 
    get_setting, 
    set_setting, 
    get_all_users,
    add_required_channel,
    remove_required_channel,
    get_all_required_channels,
    get_detailed_stats,
    add_channel_db, 
    get_all_channels, 
    remove_channel
)
from keyboards import (
    get_admin_keyboard,
    get_main_keyboard,
    get_admin_menu_keyboard,
    get_admin_stats_keyboard,
    get_admin_settings_keyboard,
    get_admin_broadcast_keyboard,
)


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

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

@router.callback_query(F.data == "admin:add_channel")
async def add_channel_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Public kanal", callback_data="admin:add_channel:public")],
        [InlineKeyboardButton(text="🔒 Private (invite) kanal", callback_data="admin:add_channel:private")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin:set_channel")]
    ])

    await call.message.answer(
        "➕ <b>Kanal qo‘shish</b>\n\n"
        "Kanal turini tanlang:",
        reply_markup=kb,
        parse_mode=ParseMode.HTML
    )
    await call.answer()
@router.callback_query(F.data == "admin:add_channel:public")
async def add_channel_public(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return

    await set_setting("admin_waiting", f"addch_public:{call.from_user.id}")

    await call.message.answer(
        "📢 <b>Public kanal qo‘shish</b>\n\n"
        "Yuboring:\n"
        "• <code>@username</code>\n"
        "yoki\n"
        "• <code>https://t.me/username</code>\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.HTML,
        reply_markup=get_admin_keyboard()
    )
    await call.answer()

@router.callback_query(F.data == "admin:add_channel:private")
async def add_channel_private_id(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return

    await set_setting("admin_waiting", f"addch_private_id:{call.from_user.id}")

    await call.message.answer(
        "🔒 <b>Private kanal qo‘shish</b>\n\n"
        "1/2) Avval kanal ID yuboring:\n"
        "• <code>-100123456789</code>\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.HTML,
        reply_markup=get_admin_keyboard()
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

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

@router.callback_query(F.data == "admin:set_channel")
async def admin_set_channel_menu(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return

    channels = await get_all_channels()  # [(chat_id, invite_link, is_private)]

    keyboard = []

    for chat_id, invite_link, is_private in channels:
        display = format_channel_display(chat_id, invite_link)
        keyboard.append([
            InlineKeyboardButton(
                text=f"{display}",
                callback_data=f"delch:{chat_id}"
            )
        ])

    keyboard.append([InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="admin:add_channel")])
    keyboard.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin:settings")])

    text = "📌 <b>Majburiy Kanallar</b>\n\n"
    if channels:
        text += f"Jami: <b>{len(channels)}</b> ta kanal\n\n"
        text += "O‘chirish uchun kanal nomini bosing."
    else:
        text += "⚠️ Hozircha kanal qo‘shilmagan."

    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode=ParseMode.HTML
    )
    await call.answer()

@router.callback_query(F.data.startswith("delch:"))
async def delete_channel_confirm(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔️ Ruxsat yo'q", show_alert=True)
        return

    chat_id = call.data.replace("delch:", "", 1)

    ok = await remove_channel(chat_id)  # sizning channels jadvalidan o‘chiradigan funksiyangiz

    if ok:
        await call.answer("✅ Kanal o'chirildi!", show_alert=True)
    else:
        await call.answer("❌ O‘chirishda xatolik!", show_alert=True)

    await admin_set_channel_menu(call)


import re

def is_invite_link(text: str) -> bool:
    t = (text or "").lower()
    return ("t.me/+" in t) or ("joinchat/" in t)

@router.message(F.text, lambda msg: msg.from_user.id in ADMIN_IDS)
async def process_admin_input(message: Message):
    marker = await get_setting("admin_waiting", "")
    if not marker or str(message.from_user.id) not in marker:
        return

    if message.text == "/cancel":
        await set_setting("admin_waiting", "")
        await message.answer("❌ Bekor qilindi", reply_markup=get_main_keyboard())
        return

    # =========================
    # LIMIT SOZLASH
    # =========================
    if marker.startswith("set_limit:"):
        try:
            new_limit = int(message.text.strip())
            if new_limit < 1:
                await message.answer("❌ Limit kamida 1 bo'lishi kerak!")
                return
            
            await set_setting("daily_limit", str(new_limit))
            await set_setting("admin_waiting", "")
            
            await message.answer(
                f"✅ <b>Kunlik limit o'zgartirildi!</b>\n\n"
                f"Yangi limit: <b>{new_limit}</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=get_main_keyboard()
            )
        except ValueError:
            await message.answer("❌ Faqat raqam kiriting! (masalan: 10)")
        return

    # =========================
    # PUBLIC: username/link
    # =========================
    if marker.startswith("addch_public:"):
        chat_id, invite_link = parse_channel_input(message.text)  # public uchun
        if not chat_id or not invite_link:
            await message.answer("❌ Noto‘g‘ri format. @username yoki https://t.me/username yuboring.")
            return

        ok = await add_channel_db(chat_id, invite_link)  # channels jadvaliga
        if not ok:
            await message.answer("⚠️ Bu kanal allaqachon qo‘shilgan!")
            return

        await set_setting("admin_waiting", "")
        await message.answer(
            f"✅ <b>Public kanal qo‘shildi!</b>\n\n"
            f"<b>ID:</b> <code>{chat_id}</code>\n"
            f"<b>Link:</b> <code>{invite_link}</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=get_main_keyboard()
        )
        return
    
    if marker.startswith("addch_private_id:"):
        raw = message.text.strip()

        # 1) faqat raqam bo‘lsa -> -100 qo‘shamiz
        if raw.isdigit():
            chat_id = f"-100{raw}"
        # 2) allaqachon -100... bo‘lsa qabul qilamiz
        elif raw.startswith("-100") and raw[4:].isdigit():
            chat_id = raw
        else:
            await message.answer(
                "❌ ID xato.\n\n"
                "Yuboring:\n"
                "• <code>1234567890</code> (faqat raqam)\n"
                "yoki\n"
                "• <code>-1001234567890</code>",
                parse_mode=ParseMode.HTML
            )
            return

        # vaqtincha ID ni settingsga qo‘yib turamiz
        await set_setting(f"tmp_private_id:{message.from_user.id}", chat_id)
        await set_setting("admin_waiting", f"addch_private_link:{message.from_user.id}")

        await message.answer(
            "2/2) Endi invite link yuboring:\n"
            "• <code>https://t.me/+ABC123...</code>\n\n"
            "Bekor qilish: /cancel",
            parse_mode=ParseMode.HTML,
            reply_markup=get_admin_keyboard()
        )
        return


    if marker.startswith("addch_private_link:"):
        link = message.text.strip()
        if not is_invite_link(link):
            await message.answer("❌ Invite link xato. Masalan: <code>https://t.me/+ABC123</code>", parse_mode=ParseMode.HTML)
            return

        chat_id = await get_setting(f"tmp_private_id:{message.from_user.id}", "")
        if not chat_id:
            await message.answer("⚠️ ID topilmadi. Qaytadan boshlang.")
            await set_setting("admin_waiting", "")
            return

        ok = await add_channel_db(chat_id, link)
        if not ok:
            await message.answer("⚠️ Bu kanal allaqachon qo‘shilgan!")
            return

        # cleanup
        await set_setting(f"tmp_private_id:{message.from_user.id}", "")
        await set_setting("admin_waiting", "")

        await message.answer(
            f"✅ <b>Private kanal qo‘shildi!</b>\n\n"
            f"<b>ID:</b> <code>{chat_id}</code>\n"
            f"<b>Invite link:</b> <code>{link}</code>\n\n"
            "Endi user join request yuborsa ✅ DB orqali o‘tadi.",
            parse_mode=ParseMode.HTML,
            reply_markup=get_main_keyboard()
        )
        return
    
    import asyncio
    if marker.startswith("broadcast:"):
        text = message.html_text if message.html_text else message.text

        users = await get_all_users()  # sizda bor
        await set_setting("admin_waiting", "")

        sent = 0
        failed = 0

        await message.answer("⏳ Xabar yuborish boshlandi...")

        for u in users:
            # get_all_users() qanday qaytaryapti bilmayman:
            # agar (id,) tuple bo'lsa:
            user_id = u[0] if isinstance(u, (tuple, list)) else u

            try:
                await message.bot.send_message(
                    chat_id=user_id,
                    text=text,
                    parse_mode=ParseMode.HTML
                )
                sent += 1
            except Exception:
                failed += 1

            await asyncio.sleep(0.03)  # flood bo'lmasin

        await message.answer(
            f"✅ Broadcast tugadi!\n\n"
            f"📨 Yuborildi: {sent}\n"
            f"❌ Yuborilmadi: {failed}",
            reply_markup=get_admin_menu_keyboard()
        )
        return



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
@router.message(lambda msg: msg.from_user.id in ADMIN_IDS)
async def process_admin_forward(message: Message):
    marker = await get_setting("admin_waiting", "")
    if not marker or str(message.from_user.id) not in marker:
        return

    if not marker.startswith("broadcast_forward:"):
        return

    # cancel
    if message.text == "/cancel":
        await set_setting("admin_waiting", "")
        await message.answer("❌ Bekor qilindi", reply_markup=get_admin_menu_keyboard())
        return

    users = await get_all_users()
    await set_setting("admin_waiting", "")

    # ✅ Qaysi xabarni nusxalash?
    # 1) reply bo‘lsa -> reply qilingan xabar
    # 2) reply bo‘lmasa -> admin yuborgan xabarning o‘zi
    src_chat_id = message.chat.id
    src_msg_id = message.reply_to_message.message_id if message.reply_to_message else message.message_id

    sent = 0
    failed = 0
    await message.answer("⏳ Forward broadcast boshlandi...")

    for u in users:
        user_id = u[0] if isinstance(u, (tuple, list)) else u
        try:
            await message.bot.copy_message(
                chat_id=user_id,
                from_chat_id=src_chat_id,
                message_id=src_msg_id
            )
            sent += 1
        except Exception as e:
            failed += 1
            # debug uchun xohlasangiz:
            # print("copy fail:", user_id, repr(e))

        await asyncio.sleep(0.03)

    await message.answer(
        f"✅ Forward broadcast tugadi!\n\n"
        f"📨 Yuborildi: {sent}\n"
        f"❌ Yuborilmadi: {failed}",
        reply_markup=get_admin_menu_keyboard()
    )
