import tempfile
import subprocess
from pathlib import Path

from aiogram import Router, F, Bot
from aiogram.types import Message, FSInputFile
from aiogram.enums import ParseMode

from database import consume_limit
from keyboards import get_result_keyboard
from utils import process_video_note_to_square, process_video_to_videonote
from handlers.saved import LAST_RESULT

router = Router()

import asyncio
from contextlib import suppress

async def start_loading_animation(msg, base="⏳ Tayyorlanmoqda", interval=0.6):
    async def _run():
        dots = ["", ".", "..", "..."]
        i = 0
        while True:
            text = f"{base}{dots[i % len(dots)]}"
            with suppress(Exception):
                await msg.edit_text(text)
            i += 1
            await asyncio.sleep(interval)

    return asyncio.create_task(_run())


async def deny_limit(message: Message):
    await message.answer(
        "❌ <b>Limitlarga yetdingiz!</b>\n\n"
        "⏰ Ertaga 00:00 da yangi kun boshlanadi.\n"
        "🔗 Referral orqali do'st chaqirsangiz bonus limit olasiz.",
        parse_mode=ParseMode.HTML
    )


@router.message(F.video_note)
async def handle_video_note(message: Message, bot: Bot):
    if not await consume_limit(message.from_user.id):
        await deny_limit(message)
        return
    
    processing_msg = await message.answer("⏳ Tayyorlanmoqda...")
    anim_task = await start_loading_animation(processing_msg)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        
        try:
            output_path = await process_video_note_to_square(
                bot,
                message.video_note.file_id,
                tmpdir
            )
            
            if not output_path:
                raise Exception("Processing failed")
            
            sent_video = await message.answer_video(
                video=FSInputFile(str(output_path), filename="square_video.mp4"),
                caption="📁 Saqlash uchun versiya",
                reply_markup=get_result_keyboard()
            )
            
            LAST_RESULT[message.from_user.id] = ("video", sent_video.video.file_id)
            
        except subprocess.CalledProcessError as e:
            err = e.stderr.decode("utf-8", errors="ignore")
            await message.answer(
                f"❌ <b>Xatolik yuz berdi:</b>\n\n<pre>{err[:1500]}</pre>",
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            await message.answer(f"❌ Xatolik: {str(e)}")
        finally:
            try:
                await processing_msg.delete()
            except Exception:
                pass


@router.message(F.video)
async def handle_video_to_videonote(message: Message, bot: Bot):
    if not await consume_limit(message.from_user.id):
        await deny_limit(message)
        return
    
    # 150 MB dan katta emasligini tekshirish
    file_size_mb = message.video.file_size / (1024 * 1024) if message.video.file_size else 0
    if file_size_mb > 150:
        await message.answer(
            "❌ <b>Fayl hajmi juda katta!</b>\n\n"
            f"📊 Sizning video hajmi: {file_size_mb:.1f} MB\n"
            "⚠️ Iltimos, 150 MB dan kichikroq video yuboring.",
            parse_mode=ParseMode.HTML
        )
        return
    
    processing_msg = await message.answer("⏳ Tayyorlanmoqda...")
    anim_task = await start_loading_animation(processing_msg)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
         
        try:
            output_path = await process_video_to_videonote(
                bot,
                message.video.file_id,
                tmpdir
            )
            
            if not output_path:
                raise Exception("Processing failed")
            
            # ✅ Sifat yaxshi bo'lsin deb 30MB qildik (main1.py logikasi)
            MAX_OUT_SIZE = 30 * 1024 * 1024
            output_size = output_path.stat().st_size
            
            if output_size > MAX_OUT_SIZE:
                # Agar hali ham katta bo'lsa, oddiy video sifatida yuborish
                sent_video = await message.answer_video(
                    video=FSInputFile(str(output_path), filename="square_video.mp4"),
                    caption=(
                        "✅ <b>Video qayta ishlandi!</b>\n\n"
                        "⚠️ Fayl hajmi katta bo'lgani uchun oddiy video sifatida yuborildi.\n"
                        "(Telegram dumaloq video uchun maksimal 12 MB)"
                    ),
                    parse_mode=ParseMode.HTML,
                    reply_markup=get_result_keyboard()
                )
                LAST_RESULT[message.from_user.id] = ("video", sent_video.video.file_id)
            else:
                # sent = await message.answer_video_note(
                #     video_note=FSInputFile(str(output_path), filename="video_note.mp4")
                # )
                sent = await message.answer_video_note(
                    video_note=FSInputFile(str(output_path), filename="video_note.mp4"),
                    reply_markup=get_result_keyboard()
                )

                # await message.answer(
                #     "✅ video → video_note (dumaloq)",
                #     reply_markup=get_result_keyboard()
                # )
                
                LAST_RESULT[message.from_user.id] = ("video_note", sent.video_note.file_id)
            
        except subprocess.CalledProcessError as e:
            err = e.stderr.decode("utf-8", errors="ignore")
            await message.answer(
                f"❌ <b>Xatolik yuz berdi:</b>\n\n<pre>{err[:1500]}</pre>",
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            await message.answer(f"❌ Xatolik: {str(e)}")
        finally:
            try:
                await processing_msg.delete()
            except Exception:
                pass



