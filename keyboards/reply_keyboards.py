from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📁 Saqlanganlar"),KeyboardButton(text="✍️ Qo'llanma")],
            [KeyboardButton(text="🔗 Referral link")],
        ],
        resize_keyboard=True
    )


def get_admin_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⬅️ Chiqish")],
        ],
        resize_keyboard=True
    )
