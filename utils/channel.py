import re
from typing import Tuple, Optional


def parse_channel_input(text: str) -> Tuple[Optional[str], Optional[str]]:
    text = text.strip()
    
    if not text:
        return None, None
    
    # Private/invite links (https://t.me/+ABC123 or https://t.me/joinchat/...)
    if "t.me/+" in text or "t.me/joinchat/" in text:
        invite_link = text
        if not invite_link.startswith("http"):
            invite_link = f"https://{invite_link}"
        
        # Extract invite hash for unique identification
        invite_hash = None
        if "/+" in invite_link:
            invite_hash = invite_link.split("/+")[-1]
        elif "/joinchat/" in invite_link:
            invite_hash = invite_link.split("/joinchat/")[-1]
        
        if invite_hash:
            # Use the hash as channel_id for private links
            channel_id = f"-100{invite_hash[:12]}"  # Create unique ID
        else:
            import hashlib
            channel_id = f"-100{hashlib.md5(text.encode()).hexdigest()[:12]}"
        
        return channel_id, invite_link
    
    # Channel ID format (-100123456789)
    if text.startswith("-100") and len(text) > 4 and text[4:].isdigit():
        channel_id = text
        # For channel IDs, use them directly as invite link
        invite_link = f"https://t.me/c/{text.replace('-100', '')}/1"
        return channel_id, invite_link
    
    # Pure number (might be channel ID without -100 prefix)
    if text.startswith("-") and text[1:].isdigit():
        channel_id = text
        invite_link = f"https://t.me/c/{text.replace('-', '')}/1"
        return channel_id, invite_link
    
    # Username formats
    username = None
    
    if "t.me/" in text:
        # Extract username from t.me link
        match = re.search(r"t\.me/([a-zA-Z0-9_]+)", text)
        if match:
            username = match.group(1)
    elif text.startswith("@"):
        username = text[1:]
    elif re.match(r"^[a-zA-Z0-9_]+$", text):
        # Plain username
        username = text
    
    if username:
        channel_id = f"@{username}"
        invite_link = f"https://t.me/{username}"
        return channel_id, invite_link
    
    return None, None


def format_channel_display(channel_id: str, invite_link: str) -> str:
    if channel_id.startswith("@"):
        return f"Kanal: {channel_id}"
    elif "/+" in invite_link or "/joinchat/" in invite_link:
        return "Kanal (Zayavkali)"
    elif channel_id.startswith("-100"):
        return f"Kanal (ID: {channel_id})"
    else:
        return f"Kanal: {channel_id}"
