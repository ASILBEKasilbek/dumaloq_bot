"""Keyboards moduli"""

from .reply_keyboards import get_main_keyboard, get_admin_keyboard
from .inline_keyboards import (
    get_result_keyboard,
    get_saved_item_keyboard,
    get_referral_keyboard,
    get_admin_menu_keyboard,
    get_admin_stats_keyboard,
    get_admin_settings_keyboard,
    get_admin_broadcast_keyboard,
)

__all__ = [
    "get_main_keyboard",
    "get_admin_keyboard",
    "get_result_keyboard",
    "get_saved_item_keyboard",
    "get_referral_keyboard",
    "get_admin_menu_keyboard",
    "get_admin_stats_keyboard",
    "get_admin_settings_keyboard",
    "get_admin_broadcast_keyboard",
]
