#!/usr/bin/env python3
"""Shared ffmpeg/ffprobe resolution for the Skilljar pipeline.

Prefers whatever is on PATH; falls back to the ffmpeg bundled with imageio-ffmpeg
(which ships no ffprobe, so duration is then parsed from ffmpeg's own banner).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


@lru_cache(maxsize=1)
def ffprobe_exe() -> str | None:
    return shutil.which("ffprobe")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kw)


def probe(path: str | Path) -> dict:
    """Return {duration, width, height, fps, has_audio, streams...} for a media file."""
    path = str(path)
    pe = ffprobe_exe()
    if pe:
        p = run([pe, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", path])
        if p.returncode == 0 and p.stdout.strip():
            data = json.loads(p.stdout)
            v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
            a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
            fps = None
            if v.get("avg_frame_rate", "0/0") not in ("0/0", "", None):
                num, _, den = v["avg_frame_rate"].partition("/")
                fps = (float(num) / float(den)) if float(den or 0) else None
            return {
                "duration": float(data.get("format", {}).get("duration") or 0.0),
                "width": v.get("width"),
                "height": v.get("height"),
                "fps": fps,
                "has_audio": a is not None,
                "audio_codec": (a or {}).get("codec_name"),
                "video_codec": v.get("codec_name"),
                "size_bytes": int(data.get("format", {}).get("size") or 0),
            }

    # No ffprobe: parse "Duration: HH:MM:SS.ss" and "1920x1080" out of ffmpeg's banner.
    p = run([ffmpeg_exe(), "-hide_banner", "-i", path])
    text = p.stderr or ""
    dur = 0.0
    m = re.search(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)", text)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    wh = re.search(r"(\d{2,5})x(\d{2,5})", text)
    return {
        "duration": dur,
        "width": int(wh.group(1)) if wh else None,
        "height": int(wh.group(2)) if wh else None,
        "fps": None,
        "has_audio": " Audio: " in text,
        "audio_codec": None,
        "video_codec": None,
        "size_bytes": Path(path).stat().st_size if Path(path).exists() else 0,
    }


def extract_frames(src: str | Path, out_dir: str | Path, fps: float = 1.0,
                   width: int = 1920) -> int:
    """fps frames per second of real content, scaled to `width`. Returns frame count."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-i", str(src),
        "-vf", f"fps={fps},scale={width}:-1", "-q:v", "3",
        str(out_dir / "frame_%05d.jpg"), "-y",
    ]
    p = run(cmd)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg frame extraction failed:\n{p.stderr[-2000:]}")
    return len(list(out_dir.glob("frame_*.jpg")))
