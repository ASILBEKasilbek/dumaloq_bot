from aiogram import Router, F
from aiogram.types import CallbackQuery

router = Router()


@router.callback_query(F.data == "check_subscription")
async def check_subscription_callback(call: CallbackQuery):
    await call.message.delete()
    await call.answer("✅ Tasdiqlandi! Botdan foydalanishingiz mumkin.", show_alert=True)
