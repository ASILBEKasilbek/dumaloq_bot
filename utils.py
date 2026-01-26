import re
import hashlib
from typing import Tuple, Optional

INV_RE = re.compile(r"^(?:https?://)?t\.me/(?:\+|joinchat/)([A-Za-z0-9_-]{5,})/?$", re.IGNORECASE)
PUB_RE = re.compile(r"^(?:https?://)?t\.me/([A-Za-z0-9_]{5,})/?$", re.IGNORECASE)
AT_RE  = re.compile(r"^@([A-Za-z0-9_]{5,})$", re.IGNORECASE)
ID_RE  = re.compile(r"^-100\d{5,}$")

def _normalize(text: str) -> str:
    t = (text or "").strip()
    # Telegram link ba'zida "https://t.me/..." yoki "t.me/..."
    if t.startswith("t.me/"):
        t = "https://" + t
    return t

def _invite_key(invite_link: str) -> str:
    h = hashlib.md5(invite_link.encode("utf-8")).hexdigest()[:12]
    return f"inv_{h}"

def parse_channel_input(text: str) -> Tuple[Optional[str], Optional[str]]:
    t = _normalize(text)
    if not t:
        return None, None

    # ✅ invite link: https://t.me/+HASH  yoki  https://t.me/joinchat/HASH
    m = INV_RE.match(t)
    if m:
        # saqlash uchun unique key
        if not t.startswith("http"):
            t = "https://" + t
        return _invite_key(t), t

    # ✅ -100... kanal id
    if ID_RE.match(t):
        return t, t

    # ✅ @username
    m = AT_RE.match(t)
    if m:
        u = m.group(1)
        return f"@{u}", f"https://t.me/{u}"

    # ✅ public link: https://t.me/username
    m = PUB_RE.match(t)
    if m:
        u = m.group(1)
        # Public username bo'lsa
        if u.lower() not in ("joinchat",):  # xavfsiz
            return f"@{u}", f"https://t.me/{u}"

    return None, None


def format_channel_display(channel_id: str, invite_link: str) -> str:
    if invite_link and ("t.me/+" in invite_link or "t.me/joinchat/" in invite_link):
        return "🔒 Zayavkali kanal"
    if channel_id.startswith("@"):
        return f"📢 {channel_id}"
    if channel_id.startswith("-100"):
        return f"🆔 {channel_id}"
    return "📌 Kanal"
