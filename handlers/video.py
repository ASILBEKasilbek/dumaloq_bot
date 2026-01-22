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
    
    processing_msg = await message.answer("⏳ Qayta ishlanmoqda...")
    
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
            
            # await message.answer_document(
            #     document=FSInputFile(str(output_path), filename="circle_black.mp4"),
            #     caption="✅ video_note → square (qora fon)",
            #     reply_markup=get_result_keyboard()
            # )
            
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
    
    processing_msg = await message.answer("⏳ Qayta ishlanmoqda...")
    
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
            
            sent = await message.answer_video_note(
                video_note=FSInputFile(str(output_path), filename="video_note.mp4")
            )
            
            await message.answer(
                "✅ video → video_note (dumaloq)",
                reply_markup=get_result_keyboard()
            )
            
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
