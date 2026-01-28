
import os
from dotenv import load_dotenv

load_dotenv()

# Bot sozlamalari
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DB_PATH = os.getenv("DB_PATH", "bot.db").strip()

# ✅ Local Bot API (katta fayllar uchun)
LOCAL_BOT_API = os.getenv("LOCAL_BOT_API", "").strip()

# Admin IDs
ADMIN_IDS = set()
_admin_raw = os.getenv("ADMIN_IDS", "").strip()
if _admin_raw:
    for x in _admin_raw.split(","):
        x = x.strip()
        if x.isdigit():
            ADMIN_IDS.add(int(x))

# Qo'llanma video manbasi
GUIDE_CHANNEL = os.getenv("GUIDE_CHANNEL", "gckjxtidtustxitixtixg").strip()
GUIDE_MESSAGE_ID = int(os.getenv("GUIDE_MESSAGE_ID", "149"))

# Referral bonus
REF_BONUS = int(os.getenv("REF_BONUS", "5"))

# Default daily limit
DEFAULT_DAILY_LIMIT = 5

# Video processing sozlamalari
VIDEO_SIZE = 640
VIDEONOTE_SIZE = 640
SHRINK_PIXELS = 2
BACKGROUND_COLOR = "white"
