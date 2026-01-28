import os
import asyncio
import tempfile
import shutil
from pathlib import Path

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, FSInputFile
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer


# ----------------- SETTINGS -----------------
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
LOCAL_BOT_API = os.getenv("LOCAL_BOT_API", "http://localhost:8082")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN topilmadi! .env faylga BOT_TOKEN=... qilib qo'ying.")

# ✅ Local Bot API serverga ulanish
session = AiohttpSession(api=TelegramAPIServer.from_base(LOCAL_BOT_API))
bot = Bot(
    token=BOT_TOKEN,
    session=session,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)

dp = Dispatcher()

MAX_IN_MB = 150
MAX_IN_BYTES = MAX_IN_MB * 1024 * 1024

MAX_SECONDS = 60

# ✅ Sifat yaxshi bo‘lsin deb 30MB qildik
MAX_OUT_MB = 30
MAX_OUT_BYTES = MAX_OUT_MB * 1024 * 1024
# --------------------------------------------


async def run_cmd(*cmd: str) -> None:
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, err = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(err.decode(errors="ignore"))


async def convert_with_params(
    input_path: Path,
    output_path: Path,
    scale: int,
    crf: int,
    fps: int,
    audio_bitrate: str,
) -> None:
    # markazdan 1:1 crop + scale + fps
    vf = f"crop=min(iw\\,ih):min(iw\\,ih),scale={scale}:{scale},fps={fps}"

    await run_cmd(
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-t", str(MAX_SECONDS),
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "fast",          # ✅ tiniqroq (veryfast dan yaxshiroq)
        "-crf", str(crf),           # ✅ 23-25 tiniq, 26-28 o'rtacha, 30+ xiralashadi
        "-profile:v", "high",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", audio_bitrate,
        "-movflags", "+faststart",
        str(output_path),
    )


async def convert_to_videonote_smart(input_path: Path, output_path: Path) -> None:
    # 1-urinish: 640p (tiniq)
    await convert_with_params(
        input_path=input_path,
        output_path=output_path,
        scale=640,
        crf=24,
        fps=30,
        audio_bitrate="96k",
    )

    # Katta chiqsa: 480p ga tushiramiz
    if output_path.exists() and output_path.stat().st_size > MAX_OUT_BYTES:
        await convert_with_params(
            input_path=input_path,
            output_path=output_path,
            scale=480,
            crf=26,
            fps=25,
            audio_bitrate="80k",
        )


async def get_local_file_or_download(file_id: str, dest: Path) -> Path:
    """
    Local Bot API’da getFile -> file_path ko'pincha ABSOLUTE path bo'ladi.
    Shunda HTTP orqali download qilish shart emas — o'sha pathni o'qiymiz.
    """
    tg_file = await bot.get_file(file_id)
    file_path = tg_file.file_path

    # Local mode: absolute path keladi
    if file_path and os.path.isabs(file_path) and Path(file_path).exists():
        return Path(file_path)

    # Aks holda: klassik download_file
    await bot.download_file(file_path, destination=dest)
    return dest


@dp.message(F.video)
async def handle_video(message: Message):
    # Kiruvchi limit (metadata bo'lsa)
    if message.video.file_size and message.video.file_size > MAX_IN_BYTES:
        await message.answer(f"❌ Video {MAX_IN_MB}MB dan katta. Kichikroq video yuboring.")
        return

    await message.answer("⏳ 1 minutga kesib, tiniq dumaloq video tayyorlayapman...")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir = Path(tmp_dir)
        in_tmp = tmp_dir / "input.mp4"
        out_video = tmp_dir / "note.mp4"

        # 1) Video path olish (local bo'lsa local path, bo'lmasa download)
        try:
            input_path = await get_local_file_or_download(message.video.file_id, in_tmp)
        except Exception as e:
            await message.answer(
                f"❌ Video olishda xatolik:\n{e}\n\n"
                "⚠️ Local telegram-bot-api server ishlayotganini tekshiring (http://localhost:8082)."
            )
            return

        # 2) Barqarorlik uchun local path bo'lsa tmp ga ko'chiramiz (iOS MOV ham bo'lishi mumkin)
        if input_path != in_tmp:
            try:
                await asyncio.to_thread(shutil.copyfile, input_path, in_tmp)
                input_path = in_tmp
            except Exception as e:
                await message.answer(f"❌ Lokal faylni ko'chirishda xatolik:\n{e}")
                return

        # 3) Convert
        try:
            await convert_to_videonote_smart(input_path, out_video)
        except Exception as e:
            await message.answer(f"❌ Video qayta ishlashda xatolik:\n{e}")
            return

        # 4) Tekshiruv
        if not out_video.exists():
            await message.answer("❌ Chiqish fayli yaratilmagan (note.mp4).")
            return

        out_size = out_video.stat().st_size
        if out_size > MAX_OUT_BYTES:
            mb = round(out_size / 1024 / 1024, 1)
            await message.answer(f"❌ Tayyor video ham katta chiqdi ({mb}MB). Kichikroq video yuboring.")
            return

        # 5) Video note yuborish
        try:
            await message.answer_video_note(video_note=FSInputFile(out_video))
        except Exception as e:
            await message.answer(f"❌ Video note yuborishda xatolik:\n{e}")


@dp.message()
async def fallback(message: Message):
    await message.answer("📹 Oddiy video yuboring — 1 minutlik dumaloq video qilib qaytaraman.")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
