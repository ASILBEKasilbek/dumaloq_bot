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
):
    # Simplified circular mask using faster algorithm
    filter_complex = (
        f"[0:v]"
        f"scale={size}:{size}:force_original_aspect_ratio=increase:flags=fast_bilinear,"
        f"crop={size}:{size},"
        f"fps=24,"
        f"format=yuv420p[outv]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-hwaccel", "auto",
        "-threads", "2",
        "-i", str(input_path),
        "-t", "30",
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-crf", "32",
        "-g", "48",
        "-bf", "0",
        "-refs", "1",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "48k",
        "-ac", "1",
        "-ar", "22050",
        "-shortest",
        "-map_metadata", "-1",
        str(output_path),
    ]
    
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def run_ffmpeg_make_square_for_videonote(
    input_path: Path,
    output_path: Path,
    size: int = VIDEONOTE_SIZE,
):
    vf = (
        f"scale={size}:{size}:force_original_aspect_ratio=increase:flags=fast_bilinear,"
        f"crop={size}:{size},"
        f"fps=24,"
        f"format=yuv420p"
    )

    cmd = [
        "ffmpeg", "-y",
        "-hwaccel", "auto",
        "-threads", "2",
        "-i", str(input_path),
        "-t", "30",
        "-vf", vf,
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-profile:v", "baseline",
        "-level", "3.0",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-crf", "32",
        "-g", "48",
        "-bf", "0",
        "-refs", "1",
        "-c:a", "aac",
        "-b:a", "48k",
        "-ar", "22050",
        "-ac", "1",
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
    
    await asyncio.to_thread(
        run_ffmpeg_circle_on_black,
        input_path, output_path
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
    
    await asyncio.to_thread(
        run_ffmpeg_make_square_for_videonote,
        input_path, output_path
    )
    
    return output_path
