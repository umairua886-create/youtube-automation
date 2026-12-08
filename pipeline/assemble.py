"""Stage 5: FFmpeg assembly.

Each scene's clip is looped/trimmed to that scene's narration length, scaled
and cropped to the output frame, then everything is concatenated, the
narration laid over it, and captions burned in.
"""
from __future__ import annotations

import subprocess
from pathlib import Path


def frame_size(cfg: dict) -> tuple[int, int]:
    return (1080, 1920) if cfg["video"]["format"] == "short" else (1920, 1080)


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(cmd)}\n{proc.stderr[-3000:]}")


def render_scene(clip: Path, duration: float, out: Path, w: int, h: int, fps: int) -> Path:
    vf = (
        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
        f"fps={fps},format=yuv420p,setsar=1"
    )
    _run([
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(clip), "-t", f"{duration:.3f}",
        "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out),
    ])
    return out


def concat_audio(parts: list[Path], out: Path) -> Path:
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
          "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(out)])
    return out


def assemble(scene_videos: list[Path], narration: Path, out: Path, cfg: dict, ass: Path | None) -> Path:
    workdir = out.parent
    listing = workdir / "scenes.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in scene_videos))
    silent = workdir / "silent.mp4"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(silent)])

    cmd = ["ffmpeg", "-y", "-i", str(silent), "-i", str(narration)]
    music = cfg["video"].get("background_music")
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        audio = "[1:a]volume=1.0[v];[2:a]volume=0.08[m];[v][m]amix=inputs=2:duration=first[a]"
    else:
        audio = "[1:a]anull[a]"
    video = f"[0:v]subtitles={ass.resolve()}[vout]" if ass else "[0:v]null[vout]"
    cmd += [
        "-filter_complex", f"{video};{audio}",
        "-map", "[vout]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out),
    ]
    _run(cmd)
    return out


def thumbnail(video: Path, text: str, out: Path, cfg: dict) -> Path:
    w, h = frame_size(cfg)
    safe = text.replace("\\", "").replace(":", "").replace("'", "")
    vf = (
        f"scale={w}:{h},drawtext=text='{safe.upper()}':fontcolor=white:fontsize={int(h * 0.12)}:"
        "borderw=8:bordercolor=black:x=(w-text_w)/2:y=(h-text_h)/2"
    )
    _run(["ffmpeg", "-y", "-ss", "2", "-i", str(video), "-frames:v", "1", "-vf", vf, str(out)])
    return out
