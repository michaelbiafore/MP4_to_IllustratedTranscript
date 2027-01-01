#!/usr/bin/env python3
"""
Fetch one Skilljar lesson's video and its official caption track from JW Platform.

The lesson page gives a media id (videoJsArgs.assetJWPlayerUrl); everything after
that is public:

    https://cdn.jwplayer.com/v2/media/<media_id>     -> JSON manifest
        sources[]: HLS manifest + progressive MP4 renditions + audio-only m4a
        tracks[]:  captions (en/fr/de/ja/ko/pt/es) as .srt, plus a thumbnail strip

The progressive cdn.jwplayer.com/videos/*.mp4 URLs answer 403 (with or without a
Referer), so the HLS manifest is the only download route -- yt-dlp handles it.

Usage:
    python scripts/skilljar_fetch_video.py <media_id> <out_dir> [--quality 1080]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_media import probe  # noqa: E402

MANIFEST = "https://cdn.jwplayer.com/v2/media/{media_id}"
HLS = "https://cdn.jwplayer.com/manifests/{media_id}.m3u8"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

DURATION_TOLERANCE_S = 2.0


class VideoError(RuntimeError):
    pass


def fetch_manifest(media_id: str) -> dict:
    r = requests.get(MANIFEST.format(media_id=media_id), headers={"User-Agent": UA}, timeout=60)
    if r.status_code != 200:
        raise VideoError(f"JW manifest for {media_id} returned {r.status_code}")
    data = r.json()
    pl = (data.get("playlist") or [{}])[0]
    return {
        "media_id": media_id,
        "title": pl.get("title"),
        "duration": float(pl.get("duration") or 0.0),
        "sources": pl.get("sources") or [],
        "tracks": pl.get("tracks") or [],
    }


def caption_tracks(man: dict, language: str = "English") -> list[dict]:
    out = []
    for t in man["tracks"]:
        if t.get("kind") != "captions":
            continue
        if language and (t.get("label") or "").lower() != language.lower():
            continue
        out.append(t)
    return out


def pick_format(media_id: str, quality: int) -> str:
    """Choose the HLS variant at <= quality, highest first. Falls back to 'best'."""
    import yt_dlp

    opts = {"quiet": True, "no_warnings": True, "noprogress": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(HLS.format(media_id=media_id), download=False)
    cands = []
    for f in info.get("formats") or []:
        h = f.get("height")
        # m3u8 variants only: the https progressive ones are 403 at the CDN.
        if h and f.get("protocol", "").startswith("m3u8"):
            cands.append((h, f["format_id"]))
    if not cands:
        return "best"
    exact = [fid for h, fid in cands if h == quality]
    if exact:
        return exact[0]
    below = sorted([(h, fid) for h, fid in cands if h <= quality], reverse=True)
    if below:
        return below[0][1]
    return sorted(cands)[0][1]


def download_video(media_id: str, out_path: Path, quality: int = 1080) -> Path:
    import yt_dlp

    fmt = pick_format(media_id, quality)
    opts = {
        "format": fmt,
        "outtmpl": str(out_path.with_suffix(".%(ext)s")),
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,          # the default writer floods a tool transcript
        "retries": 5,
        "fragment_retries": 10,
        "merge_output_format": "mp4",
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([HLS.format(media_id=media_id)])
    produced = sorted(out_path.parent.glob(out_path.stem + ".*"))
    produced = [p for p in produced if p.suffix.lower() in (".mp4", ".mkv", ".ts", ".webm")]
    if not produced:
        raise VideoError(f"yt-dlp produced no video file for {media_id} (format {fmt})")
    return produced[0]


def download_srt(track_url: str, out_path: Path) -> Path:
    r = requests.get(track_url, headers={"User-Agent": UA}, timeout=60)
    if r.status_code != 200:
        raise VideoError(f"caption track {track_url} returned {r.status_code}")
    out_path.write_text(r.text, encoding="utf-8")
    return out_path


def fetch_lesson_video(media_id: str, out_dir: Path, *, quality: int = 1080,
                       language: str = "English", resume: bool = True,
                       want_captions: bool = True) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = out_dir / "lesson.mp4"
    srt = out_dir / "lesson.srt"
    meta_path = out_dir / "ffprobe.json"

    man = fetch_manifest(media_id)

    if resume and mp4.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if abs(meta.get("duration", 0) - man["duration"]) <= DURATION_TOLERANCE_S:
            if not want_captions or srt.exists() or not caption_tracks(man, language):
                return {**meta, "cached": True, "jw_title": man["title"],
                        "jw_duration": man["duration"]}

    produced = download_video(media_id, mp4, quality)
    if produced != mp4:
        produced.replace(mp4)

    meta = probe(mp4)
    meta.update({"media_id": media_id, "jw_title": man["title"], "jw_duration": man["duration"],
                 "quality_requested": quality})

    delta = abs(meta["duration"] - man["duration"])
    if delta > DURATION_TOLERANCE_S:
        # One retry, then fail loudly: a short file is a truncated HLS pull, which is
        # exactly the silent failure that produced incomplete transcripts by hand.
        mp4.unlink(missing_ok=True)
        produced = download_video(media_id, mp4, quality)
        if produced != mp4:
            produced.replace(mp4)
        meta2 = probe(mp4)
        meta.update({k: meta2[k] for k in meta2})
        delta = abs(meta["duration"] - man["duration"])
        if delta > DURATION_TOLERANCE_S:
            raise VideoError(
                f"{media_id}: downloaded {meta['duration']:.1f}s but the JW manifest says "
                f"{man['duration']:.1f}s (delta {delta:.1f}s > {DURATION_TOLERANCE_S}s). "
                "Truncated download -- not usable."
            )

    tracks = caption_tracks(man, language)
    meta["captions_available"] = [t.get("label") for t in man["tracks"] if t.get("kind") == "captions"]
    if want_captions and tracks:
        download_srt(tracks[0]["file"], srt)
        meta["srt"] = srt.name
        meta["srt_cues"] = len(re.findall(r"^\d+\s*$", srt.read_text(encoding="utf-8"), re.M))
    else:
        meta["srt"] = None
        meta["srt_cues"] = 0

    meta["cached"] = False
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser(description="Download a Skilljar lesson video + captions.")
    ap.add_argument("media_id")
    ap.add_argument("out_dir")
    ap.add_argument("--quality", type=int, default=1080)
    ap.add_argument("--language", default="English")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--no-resume", action="store_true")
    a = ap.parse_args()
    try:
        meta = fetch_lesson_video(a.media_id, Path(a.out_dir), quality=a.quality,
                                  language=a.language, resume=not a.no_resume,
                                  want_captions=not a.no_captions)
    except VideoError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    print(f"{meta['jw_title']}")
    print(f"  {meta['width']}x{meta['height']} {meta['duration']:.1f}s "
          f"(manifest {meta['jw_duration']:.1f}s) audio={meta['has_audio']} "
          f"{meta['size_bytes']/1e6:.1f} MB{' [cached]' if meta.get('cached') else ''}")
    print(f"  captions: {meta['srt_cues']} cues; available: {', '.join(meta['captions_available'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
