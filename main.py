import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from database import db_init
from middlewares import ChannelCheckMiddleware

# Handlers
from handlers import (
    start_router,
    video_router,
    saved_router,
    referral_router,
    admin_router,
    guide_router,
    channel_check_router,
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    
    if not BOT_TOKEN:
        raise RuntimeError("❌ BOT_TOKEN .env faylida topilmadi!")
    
    logger.info("🚀 Bot ishga tushmoqda...")
    
    # Database init
    await db_init()
    logger.info("✅ Database tayyor")
    
    # Bot va Dispatcher
    bot = Bot(
        BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    
    # Middleware (majburiy kanal tekshiruvi)
    dp.message.middleware(ChannelCheckMiddleware())
    dp.callback_query.middleware(ChannelCheckMiddleware())
    logger.info("✅ Middleware yuklandi")
    
    # Routers
    dp.include_router(channel_check_router)  # Birinchi
    dp.include_router(start_router)
    dp.include_router(guide_router)
    dp.include_router(referral_router)
    dp.include_router(saved_router)
    dp.include_router(video_router)
    dp.include_router(admin_router)  # Oxirgi
    logger.info("✅ Handlerlar yuklandi")
    
    # Bot info
    bot_info = await bot.get_me()
    logger.info(f"✅ Bot: @{bot_info.username}")
    
    # Start polling
    logger.info("▶️  Polling boshlandi...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⏹ Bot to'xtatildi")
