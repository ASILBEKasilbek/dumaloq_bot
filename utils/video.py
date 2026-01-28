import subprocess
from pathlib import Path
from typing import Optional
import os
import shutil

from config import VIDEO_SIZE, VIDEONOTE_SIZE, SHRINK_PIXELS, BACKGROUND_COLOR


async def get_local_file_or_download(bot, file_id: str, dest_path: Path) -> Path:
    """
    Local Bot API'da getFile -> file_path absolute path bo'ladi.
    Shunda HTTP orqali download qilish shart emas — o'sha pathni o'qiymiz.
    """
    import asyncio
    
    tg_file = await bot.get_file(file_id)
    file_path = tg_file.file_path
    
    # Local mode: absolute path keladi va fayl mavjud
    if file_path and os.path.isabs(file_path) and Path(file_path).exists():
        # Local faylni tmp ga ko'chiramiz
        await asyncio.to_thread(shutil.copyfile, file_path, dest_path)
        return dest_path
    
    # Aks holda: klassik download_file (oddiy Telegram server)
    await bot.download_file(file_path, destination=dest_path)
    return dest_path


def run_ffmpeg_circle_on_black(
    input_path: Path,
    output_path: Path,
    size: int = VIDEO_SIZE,
    bg: str = BACKGROUND_COLOR,
    shrink_px: int = SHRINK_PIXELS,
    is_large_file: bool = False,
):
    # Agar katta file bo'lsa, kichik size va ko'proq siqish
    if is_large_file:
        size = 480
        crf = 28
        bitrate_audio = "64k"
    else:
        crf = 23
        bitrate_audio = "128k"
    
    # Simplified circular mask using faster algorithm
    filter_complex = (
        f"[0:v]"
        f"scale={size}:{size}:force_original_aspect_ratio=increase:flags=fast_bilinear,"
        f"crop={size}:{size},"
        f"fps=30,"
        f"format=yuv420p[outv]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-hwaccel", "auto",
        "-threads", "4",
        "-i", str(input_path),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-crf", str(crf),
        "-g", "60",
        "-bf", "0",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", bitrate_audio,
        "-ac", "2",
        "-ar", "48000",
        "-shortest",
        "-map_metadata", "-1",
        str(output_path),
    ]
    
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def run_ffmpeg_make_square_for_videonote(
    input_path: Path,
    output_path: Path,
    scale: int = 640,
    crf: int = 24,
    fps: int = 30,
    audio_bitrate: str = "96k",
    duration: float = None,
):
    # 1 minutdan ortiq bo'lsa, faqat birinchi 1 minutni olish
    max_duration = "60" if duration and duration > 60 else None
    
    # ✅ main1.py logikasi: avval markazdan kvadrat kesish, keyin scale
    # crop=min(iw,ih):min(iw,ih) - eng kichik tomonni oladi, markazdan kesadi
    vf = f"crop=min(iw\\,ih):min(iw\\,ih),scale={scale}:{scale},fps={fps}"

    cmd = [
        "ffmpeg", "-y",
        "-i", str(input_path),
    ]
    
    # Duration limit
    if max_duration:
        cmd.extend(["-t", max_duration])
    
    cmd.extend([
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "fast",  # ✅ tiniqroq (ultrafast dan yaxshiroq)
        "-crf", str(crf),   # ✅ 24-26 tiniq sifat
        "-profile:v", "high",  # ✅ yaxshiroq sifat (baseline emas)
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", audio_bitrate,
        "-movflags", "+faststart",
        str(output_path),
    ])
    
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


async def process_video_note_to_square(
    bot,
    file_id: str,
    tmpdir: Path
) -> Optional[Path]:
    import asyncio
    
    input_path = tmpdir / "input.mp4"
    output_path = tmpdir / "circle_black.mp4"
    
    # ✅ Local Bot API uchun
    await get_local_file_or_download(bot, file_id, input_path)
    
    # File hajmini tekshirish (12MB = 12 * 1024 * 1024 bytes)
    file_size = input_path.stat().st_size
    is_large = file_size > 12 * 1024 * 1024
    
    await asyncio.to_thread(
        run_ffmpeg_circle_on_black,
        input_path, output_path, is_large_file=is_large
    )
    
    return output_path


async def process_video_to_videonote(
    bot,
    file_id: str,
    tmpdir: Path
) -> Optional[Path]:
    import asyncio
    import json
    
    input_path = tmpdir / "input.mp4"
    output_path = tmpdir / "videonote_ready.mp4"
    
    # ✅ Local Bot API uchun
    await get_local_file_or_download(bot, file_id, input_path)
    
    # Video davomiyligini olish (ffprobe bilan)
    duration = None
    try:
        probe_cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            str(input_path)
        ]
        result = subprocess.run(probe_cmd, capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            duration = float(data.get("format", {}).get("duration", 0))
    except Exception:
        pass
    
    # ✅ main1.py logikasi: 30MB limit (12MB emas!)
    # Sifat yaxshi bo'lsin deb 30MB qildik
    MAX_OUT_SIZE = 30 * 1024 * 1024
    
    # ✅ 1-urinish: 640p tiniq sifat (crf=24, fps=30)
    await asyncio.to_thread(
        run_ffmpeg_make_square_for_videonote,
        input_path, output_path,
        scale=640, crf=24, fps=30, audio_bitrate="96k",
        duration=duration
    )
    
    # ✅ Agar 30MB dan katta chiqsa: 480p ga tushiramiz (crf=26, fps=25)
    if output_path.exists() and output_path.stat().st_size > MAX_OUT_SIZE:
        await asyncio.to_thread(
            run_ffmpeg_make_square_for_videonote,
            input_path, output_path,
            scale=480, crf=26, fps=25, audio_bitrate="80k",
            duration=duration
        )
    
    # ✅ Yana katta bo'lsa: 360p juda ko'p siqish (crf=30, fps=24)
    if output_path.exists() and output_path.stat().st_size > MAX_OUT_SIZE:
        await asyncio.to_thread(
            run_ffmpeg_make_square_for_videonote,
            input_path, output_path,
            scale=360, crf=30, fps=24, audio_bitrate="64k",
            duration=duration
        )
    
    return output_path
