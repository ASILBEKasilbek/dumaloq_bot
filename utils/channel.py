import re
from typing import Tuple, Optional


def parse_channel_input(text: str) -> Tuple[Optional[str], Optional[str]]:
    text = text.strip()
    
    if not text:
        return None, None
    
    if "t.me/+" in text or "t.me/joinchat/" in text:
        invite_link = text
        if not invite_link.startswith("http"):
            invite_link = f"https://{invite_link}"
        
        import hashlib
        channel_id = f"invite_{hashlib.md5(text.encode()).hexdigest()[:10]}"
        return channel_id, invite_link
    
    if text.startswith("-100") and text[1:].isdigit():
        channel_id = text
        invite_link = f"https://t.me/c/{text.replace('-100', '')}"
        return channel_id, invite_link
    
    username = None
    
    if "t.me/" in text:
        match = re.search(r"t\.me/([a-zA-Z0-9_]+)", text)
        if match:
            username = match.group(1)
    elif text.startswith("@"):
        username = text[1:]
    else:
        username = text
    
    if username:
        channel_id = f"@{username}"
        invite_link = f"https://t.me/{username}"
        return channel_id, invite_link
    
    return None, None


def format_channel_display(channel_id: str, invite_link: str) -> str:
    if channel_id.startswith("@"):
        return f"📢 {channel_id}"
    elif channel_id.startswith("-100"):
        return f"📢 Kanal ID: {channel_id}"
    elif channel_id.startswith("invite_"):
        return "📢 Kanal (zayavkali link)"
    else:
        return f"📢 {channel_id}"
