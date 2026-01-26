from datetime import datetime, date
from typing import Optional, List, Tuple
import aiosqlite

from config import DB_PATH, DEFAULT_DAILY_LIMIT


CREATE_SQL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  user_id INTEGER PRIMARY KEY,
  joined_at TEXT NOT NULL,
  last_day TEXT NOT NULL,
  used_today INTEGER NOT NULL DEFAULT 0,
  bonus INTEGER NOT NULL DEFAULT 0,
  referred_by INTEGER,
  ref_count INTEGER NOT NULL DEFAULT 0,
  last_active TEXT,
  is_blocked INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS videos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  media_type TEXT NOT NULL,
  file_id TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stats (
  key TEXT PRIMARY KEY,
  value INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS join_requests (
  user_id INTEGER NOT NULL,
  channel_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, channel_id)
);

CREATE TABLE IF NOT EXISTS channels (
  chat_id TEXT PRIMARY KEY,          -- @username yoki -100123...
  invite_link TEXT NOT NULL,
  is_private INTEGER NOT NULL DEFAULT 0, -- 1=invite-only, 0=public
  created_at TEXT NOT NULL
);

"""


async def db_init():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(CREATE_SQL)
        
        # Migration: Add new columns if they don't exist
        try:
            # Check if last_active column exists
            cur = await db.execute("PRAGMA table_info(users)")
            columns = await cur.fetchall()
            column_names = [col[1] for col in columns]
            
            if "last_active" not in column_names:
                await db.execute("ALTER TABLE users ADD COLUMN last_active TEXT")
                # Set last_active to joined_at for existing users
                await db.execute("UPDATE users SET last_active = joined_at WHERE last_active IS NULL")
            
            if "is_blocked" not in column_names:
                await db.execute("ALTER TABLE users ADD COLUMN is_blocked INTEGER NOT NULL DEFAULT 0")
        except Exception as e:
            print(f"Migration warning: {e}")
        
        cur = await db.execute("SELECT value FROM settings WHERE key='daily_limit'")
        row = await cur.fetchone()
        if not row:
            await db.execute(
                "INSERT INTO settings(key,value) VALUES('daily_limit',?)",
                (str(DEFAULT_DAILY_LIMIT),)
            )
        
        for k in ["total_conversions"]:
            cur = await db.execute("SELECT value FROM stats WHERE key=?", (k,))
            if not await cur.fetchone():
                await db.execute("INSERT INTO stats(key,value) VALUES(?,0)", (k,))
        
        await db.commit()


async def get_setting(key: str, default: str = "") -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key=?", (key,))
        row = await cur.fetchone()
        return row[0] if row else default


async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value)
        )
        await db.commit()


async def ensure_user(user_id: int):
    today = date.today().isoformat()
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        
        if not row:
            await db.execute(
                "INSERT INTO users(user_id, joined_at, last_day, used_today, bonus, ref_count, last_active, is_blocked) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (user_id, now, today, 0, 0, 0, now, 0)
            )
        else:
            cur2 = await db.execute(
                "SELECT last_day, used_today FROM users WHERE user_id=?", 
                (user_id,)
            )
            ld, _used = await cur2.fetchone()
            if ld != today:
                await db.execute(
                    "UPDATE users SET last_day=?, used_today=0, last_active=? WHERE user_id=?",
                    (today, now, user_id)
                )
            else:
                await db.execute(
                    "UPDATE users SET last_active=? WHERE user_id=?",
                    (now, user_id)
                )
        
        await db.commit()


async def apply_referral(new_user_id: int, referrer_id: Optional[int]):
    if not referrer_id or referrer_id == new_user_id:
        return

    from config import REF_BONUS
    
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT referred_by FROM users WHERE user_id=?", (new_user_id,))
        row = await cur.fetchone()
        if not row or row[0] is not None:
            return
        
        cur2 = await db.execute("SELECT user_id FROM users WHERE user_id=?", (referrer_id,))
        if not await cur2.fetchone():
            return
        
        await db.execute(
            "UPDATE users SET referred_by=? WHERE user_id=?", 
            (referrer_id, new_user_id)
        )
        
        await db.execute(
            "UPDATE users SET bonus = bonus + ?, ref_count = ref_count + 1 WHERE user_id=?",
            (REF_BONUS, referrer_id)
        )
        await db.commit()


async def get_user_limits(user_id: int) -> Tuple[int, int, int, int]:
    await ensure_user(user_id)
    daily_limit = int(await get_setting("daily_limit", str(DEFAULT_DAILY_LIMIT)))

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT used_today, bonus FROM users WHERE user_id=?", 
            (user_id,)
        )
        used_today, bonus = await cur.fetchone()

    available = max(daily_limit - used_today, 0) + max(bonus, 0)
    return daily_limit, used_today, bonus, available


async def consume_limit(user_id: int) -> bool:
    await ensure_user(user_id)
    daily_limit = int(await get_setting("daily_limit", str(DEFAULT_DAILY_LIMIT)))

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT used_today, bonus FROM users WHERE user_id=?", 
            (user_id,)
        )
        used_today, bonus = await cur.fetchone()

        daily_left = daily_limit - used_today
        if daily_left > 0:
            await db.execute(
                "UPDATE users SET used_today = used_today + 1 WHERE user_id=?", 
                (user_id,)
            )
        elif bonus > 0:
            await db.execute(
                "UPDATE users SET bonus = bonus - 1 WHERE user_id=?", 
                (user_id,)
            )
        else:
            return False

        await db.execute(
            "UPDATE stats SET value=value+1 WHERE key='total_conversions'"
        )
        await db.commit()
        return True


async def save_video(user_id: int, media_type: str, file_id: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO videos(user_id, media_type, file_id, created_at) VALUES(?,?,?,?)",
            (user_id, media_type, file_id, datetime.utcnow().isoformat())
        )
        await db.commit()
        return cur.lastrowid


async def delete_video(user_id: int, video_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "DELETE FROM videos WHERE id=? AND user_id=?",
            (video_id, user_id)
        )
        await db.commit()
        return cur.rowcount > 0


async def list_videos(user_id: int) -> List[Tuple]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, media_type, file_id, created_at FROM videos "
            "WHERE user_id=? ORDER BY id DESC",
            (user_id,)
        )
        return await cur.fetchall()


async def count_stats() -> Tuple[int, int, int]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur1 = await db.execute("SELECT COUNT(*) FROM users")
        users = (await cur1.fetchone())[0]
        
        cur2 = await db.execute("SELECT COUNT(*) FROM videos")
        vids = (await cur2.fetchone())[0]
        
        cur3 = await db.execute("SELECT value FROM stats WHERE key='total_conversions'")
        conv = (await cur3.fetchone())[0]
    
    return users, vids, conv


async def get_detailed_stats() -> dict:
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    time_24h = (now - timedelta(hours=24)).isoformat()
    time_7d = (now - timedelta(days=7)).isoformat()
    time_30d = (now - timedelta(days=30)).isoformat()
    
    async with aiosqlite.connect(DB_PATH) as db:
        # Total subscribers
        cur = await db.execute("SELECT COUNT(*) FROM users WHERE is_blocked=0")
        total_subscribers = (await cur.fetchone())[0]
        
        # Active subscribers (used bot in last 30 days)
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE is_blocked=0 AND last_active >= ?",
            (time_30d,)
        )
        active_subscribers = (await cur.fetchone())[0]
        
        # Blocked users
        cur = await db.execute("SELECT COUNT(*) FROM users WHERE is_blocked=1")
        blocked_users = (await cur.fetchone())[0]
        
        # New subscribers last 24h
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE joined_at >= ?",
            (time_24h,)
        )
        new_24h = (await cur.fetchone())[0]
        
        # New subscribers last 7d
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE joined_at >= ?",
            (time_7d,)
        )
        new_7d = (await cur.fetchone())[0]
        
        # New subscribers last 30d
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE joined_at >= ?",
            (time_30d,)
        )
        new_30d = (await cur.fetchone())[0]
        
        # Active users last 24h
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE last_active >= ?",
            (time_24h,)
        )
        active_24h = (await cur.fetchone())[0]
        
        # Active users last 7d
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE last_active >= ?",
            (time_7d,)
        )
        active_7d = (await cur.fetchone())[0]
        
        # Active users last 30d
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE last_active >= ?",
            (time_30d,)
        )
        active_30d = (await cur.fetchone())[0]
        
        # Saved videos
        cur = await db.execute("SELECT COUNT(*) FROM videos")
        saved_videos = (await cur.fetchone())[0]
        
        # Total conversions
        cur = await db.execute("SELECT value FROM stats WHERE key='total_conversions'")
        total_conversions = (await cur.fetchone())[0]
    
    return {
        "total_subscribers": total_subscribers,
        "active_subscribers": active_subscribers,
        "blocked_users": blocked_users,
        "new_24h": new_24h,
        "new_7d": new_7d,
        "new_30d": new_30d,
        "active_24h": active_24h,
        "active_7d": active_7d,
        "active_30d": active_30d,
        "saved_videos": saved_videos,
        "total_conversions": total_conversions
    }


async def get_all_users() -> List[int]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users")
        return [r[0] for r in await cur.fetchall()]


async def add_required_channel(channel_id: str, invite_link: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT value FROM settings WHERE key=?",
            (f"channel_{channel_id}",)
        )
        if await cur.fetchone():
            return False
        
        await db.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?)",
            (f"channel_{channel_id}", invite_link)
        )
        await db.commit()
        return True


async def remove_required_channel(channel_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "DELETE FROM settings WHERE key=?",
            (f"channel_{channel_id}",)
        )
        await db.commit()
        return cur.rowcount > 0


async def get_all_required_channels() -> List[Tuple[str, str]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT key, value FROM settings WHERE key LIKE 'channel_%'"
        )
        results = []
        for key, value in await cur.fetchall():
            channel_id = key.replace("channel_", "")
            results.append((channel_id, value))
        return results



async def add_join_request(user_id: int, channel_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO join_requests(user_id, channel_id, created_at) VALUES(?,?,?)",
            (user_id, str(channel_id), datetime.utcnow().isoformat())
        )
        await db.commit()

async def has_join_request(user_id: int, channel_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT 1 FROM join_requests WHERE user_id=? AND channel_id=?",
            (user_id, str(channel_id))
        )
        return await cur.fetchone() is not None


async def remove_join_request(user_id: int, channel_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM join_requests WHERE user_id=? AND channel_id=?",
            (user_id, str(channel_id))
        )
        await db.commit()


def is_private_link(link: str) -> bool:
    link = (link or "").lower()
    return ("t.me/+" in link) or ("joinchat/" in link)

async def add_channel_db(chat_id: str, invite_link: str) -> bool:
    chat_id = str(chat_id).strip()
    invite_link = str(invite_link).strip()
    private = 1 if is_private_link(invite_link) else 0

    async with aiosqlite.connect(DB_PATH) as db:
        # uniq check
        cur = await db.execute("SELECT 1 FROM channels WHERE chat_id=?", (chat_id,))
        if await cur.fetchone():
            return False

        await db.execute(
            "INSERT INTO channels(chat_id, invite_link, is_private, created_at) VALUES(?,?,?,?)",
            (chat_id, invite_link, private, datetime.utcnow().isoformat())
        )
        await db.commit()
        return True

async def remove_channel(chat_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("DELETE FROM channels WHERE chat_id=?", (str(chat_id),))
        await db.commit()
        return cur.rowcount > 0

async def get_all_channels() -> List[Tuple[str, str, int]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT chat_id, invite_link, is_private FROM channels ORDER BY created_at DESC")
        return await cur.fetchall()
