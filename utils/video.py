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
    alpha_expr = (
        f"if(lte((X-W/2)*(X-W/2)+(Y-H/2)*(Y-H/2),"
        f"(W/2-{shrink_px})*(W/2-{shrink_px})),255,0)"
    )

    filter_complex = (
        f"[0:v]"
        f"scale={size}:{size}:force_original_aspect_ratio=increase,"
        f"crop={size}:{size},"
        f"format=rgba,"
        f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{alpha_expr}'"
        f"[circ];"
        f"color=c={bg}:s={size}x{size}:r=30[bg];"
        f"[bg][circ]overlay=0:0:format=auto,format=yuv420p[outv]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-hwaccel", "auto",
        "-i", str(input_path),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-crf", "30",
        "-g", "60",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "64k",
        "-ac", "1",
        "-ar", "44100",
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
        f"scale={size}:{size}:force_original_aspect_ratio=increase,"
        f"crop={size}:{size},"
        f"fps=25,"
        f"format=yuv420p"
    )

    cmd = [
        "ffmpeg", "-y",
        "-hwaccel", "auto",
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
        "-crf", "30",
        "-g", "50",
        "-c:a", "aac",
        "-b:a", "64k",
        "-ar", "44100",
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
