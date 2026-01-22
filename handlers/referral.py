from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.enums import ParseMode

from database import get_user_limits
from keyboards import get_referral_keyboard

router = Router()


@router.message(F.text == "🔗 Referral link")
async def referral_link(message: Message):
    user_id = message.from_user.id
    bot = message.bot
    info = await bot.get_me()
    
    ref_link = f"https://t.me/{info.username}?start=ref_{user_id}"
    
    await message.answer(
        f"🔗 <b>Sizning referral linkingiz:</b>\n\n"
        f"<code>{ref_link}</code>\n\n"
        "👥 Do'stlaringizni taklif qiling va har bir do'st uchun bonus imkoniyat oling!",
        reply_markup=get_referral_keyboard(ref_link),
        parse_mode=ParseMode.HTML
    )


@router.callback_query(F.data == "limit_status")
async def limit_status(call: CallbackQuery):
    daily_limit, used_today, bonus, available = await get_user_limits(call.from_user.id)
    
    left_daily = max(daily_limit - used_today, 0)
    text = (
        "📊 <b>Sizning limit holatingiz:</b>\n\n"
        f"📅 Kunlik limit: <b>{used_today}/{daily_limit}</b>\n"
        f"🎁 Bonus imkoniyatlar: <b>{bonus}</b>\n"
        f"💫 Jami mavjud: <b>{available}</b>\n\n"
    )
    
    if available <= 0:
        text += (
            "❌ <b>Limitlarga yetdingiz!</b>\n"
            "⏰ Ertaga 00:00 da yangi kun boshlanadi.\n\n"
            "🔗 Referral orqali do'st chaqirsangiz bonus limit olasiz."
        )
    else:
        text += "✅ <b>Yana ishlatishingiz mumkin.</b>"
    
    await call.answer()
    await call.message.answer(text, parse_mode=ParseMode.HTML)
