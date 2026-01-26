from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart

from database.db import ensure_user, apply_referral
from keyboards import get_main_keyboard

router = Router()


@router.message(CommandStart())
async def start_cmd(message: Message):
    user_id = message.from_user.id
    
    await ensure_user(user_id)
    print(123)
    referrer_id = None
    if message.text and len(message.text.split()) > 1:
        payload = message.text.split()[1].strip()
        if payload.startswith("ref_"):
            ref_str = payload.replace("ref_", "").strip()
            if ref_str.isdigit():
                referrer_id = int(ref_str)
    
    if referrer_id:
        await apply_referral(user_id, referrer_id)
    
    await message.answer(
        "🎉 Assalomu alaykum!\n\n"
        "🎥 Video yuboring — men uni kerakli formatga aylantirib beraman.\n\n"
        "📌 <b>Qanday ishlaydi:</b>\n"
        "• Dumaloq video → To'rtburchak video\n"
        "• Oddiy video → Dumaloq video\n\n",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )
