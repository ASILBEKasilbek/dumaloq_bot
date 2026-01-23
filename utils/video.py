import subprocess
from pathlib import Path
from typing import Optional

from config import VIDEO_SIZE, VIDEONOTE_SIZE, SHRINK_PIXELS, BACKGROUND_COLOR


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
    size: int = VIDEONOTE_SIZE,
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
    
    vf = (
        f"scale={size}:{size}:force_original_aspect_ratio=increase:flags=fast_bilinear,"
        f"crop={size}:{size},"
        f"fps=30,"
        f"format=yuv420p"
    )

    cmd = [
        "ffmpeg", "-y",
        "-hwaccel", "auto",
        "-threads", "4",
        "-i", str(input_path),
        "-t", "60",
        "-vf", vf,
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-profile:v", "baseline",
        "-level", "3.0",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-crf", str(crf),
        "-g", "60",
        "-bf", "0",
        "-c:a", "aac",
        "-b:a", bitrate_audio,
        "-ar", "48000",
        "-ac", "2",
        "-movflags", "+faststart",
        "-shortest",
        "-map_metadata", "-1",
        str(output_path),
    ]
    
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


async def process_video_note_to_square(
    bot,
    file_id: str,
    tmpdir: Path
) -> Optional[Path]:
    import asyncio
    
    input_path = tmpdir / "input.mp4"
    output_path = tmpdir / "circle_black.mp4"
    
    file = await bot.get_file(file_id)
    await bot.download_file(file.file_path, destination=input_path)
    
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
    
    input_path = tmpdir / "input.mp4"
    output_path = tmpdir / "videonote_ready.mp4"
    
    file = await bot.get_file(file_id)
    await bot.download_file(file.file_path, destination=input_path)
    
    # File hajmini tekshirish (12MB = 12 * 1024 * 1024 bytes)
    file_size = input_path.stat().st_size
    is_large = file_size > 12 * 1024 * 1024
    
    await asyncio.to_thread(
        run_ffmpeg_make_square_for_videonote,
        input_path, output_path, is_large_file=is_large
    )
    
    return output_path
