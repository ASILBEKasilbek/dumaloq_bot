from .start import router as start_router
from .video import router as video_router
from .saved import router as saved_router
from .referral import router as referral_router
from .admin import router as admin_router
from .guide import router as guide_router
from .channel_check import router as channel_check_router

__all__ = [
    "start_router",
    "video_router",
    "saved_router",
    "referral_router",
    "admin_router",
    "guide_router",
    "channel_check_router",
]
