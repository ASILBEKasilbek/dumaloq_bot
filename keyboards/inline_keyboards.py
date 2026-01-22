from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_result_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📁 Saqlash", callback_data="save:last"),
            InlineKeyboardButton(text="🗑 O'chirish", callback_data="delmsg")
        ]
    ])


def get_saved_item_keyboard(video_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"delete_saved:{video_id}")]
    ])


def get_referral_keyboard(ref_link: str) -> InlineKeyboardMarkup:
    share_url = f"https://t.me/share/url?url={ref_link}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Do'stlarga ulashish", url=share_url)],
        [InlineKeyboardButton(text="📊 Limit holati", callback_data="limit_status")]
    ])


def get_admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats"),
            InlineKeyboardButton(text="⚙️ Sozlamalar", callback_data="admin:settings")
        ],
        [
            InlineKeyboardButton(text="📣 Xabar yuborish", callback_data="admin:broadcast"),
        ],
        [
            InlineKeyboardButton(text="🔙 Yopish", callback_data="admin:close")
        ]
    ])


def get_admin_stats_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin:menu")]
    ])


def get_admin_settings_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚙️ Kunlik limit", callback_data="admin:set_limit"),
        ],
        [
            InlineKeyboardButton(text="📌 Kanal sozlash", callback_data="admin:set_channel"),
        ],
        [
            InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin:menu")
        ]
    ])


def get_admin_broadcast_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📝 Oddiy xabar", callback_data="broadcast:text"),
        ],
        [
            InlineKeyboardButton(text="↗️ Forward xabar", callback_data="broadcast:forward"),
        ],
        [
            InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin:menu")
        ]
    ])


def get_channel_check_keyboard(invite_link: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Kanalga qo'shilish", url=invite_link)],
        [InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_subscription")]
    ])
