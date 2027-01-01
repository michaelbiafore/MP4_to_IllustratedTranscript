#!/usr/bin/env python3
"""
Transcribe the lectures a Udemy course ships no caption track for.

Most lectures come with captions (publisher-written or Udemy auto-generated) and those
are always preferred — they cost nothing and carry the publisher's own spelling. But a
course can simply have gaps: in *The Agentic AI Security Masterclass*, nine Lab
lectures have `captions: []` while every narrated lecture has a track. Left alone those
labs land in the document as a heading with no words under it.

Where the lecture also has a downloadable MP4 — true for every gap measured, because
the DRM'd lectures are the recap videos and those *do* carry captions — faster-whisper
fills it. The result is written as `lesson.srt`/`lesson.vtt` beside the real ones so
`skilljar_build_transcript.py` reads it with no special case, and `lesson.json` records
`caption_source: "whisper"` so the intro blockquote can declare it rather than passing
machine transcription off as the publisher's words.

A lecture with neither captions nor video is reported and skipped: nothing can be done
for it automatically, and silently emitting an empty section would hide that.

Usage:
    python scripts/udemy_whisper_gaps.py <course_root|module_dir> [--model large-v3-turbo]
                                         [--device auto] [--dry-run] [--force]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Hugging Face's Xet transfer protocol is blocked on many networks and shows up as a
# download stalled at 0 bytes; the classic LFS CDN is far more reliable.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def ts_vtt(t: float) -> str:
    h, rem = divmod(max(0.0, t), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def ts_srt(t: float) -> str:
    return ts_vtt(t).replace(".", ",")


def write_tracks(d: Path, segs: list[dict]) -> None:
    vtt = ["WEBVTT", ""]
    srt = []
    for i, s in enumerate(segs, 1):
        a, b, text = ts_vtt(s["start"]), ts_vtt(s["end"]), s["text"].strip()
        vtt += [f"{a} --> {b}", text, ""]
        srt += [str(i), f"{ts_srt(s['start'])} --> {ts_srt(s['end'])}", text, ""]
    (d / "lesson.vtt").write_text("\n".join(vtt), encoding="utf-8")
    (d / "lesson.srt").write_text("\n".join(srt), encoding="utf-8")


def find_gaps(root: Path, force: bool) -> list[Path]:
    """Lesson directories with no caption cues. Accepts a course root or one module."""
    out = []
    for lj in sorted(root.glob("*/L[0-9][0-9]_*/lesson.json")) + \
            sorted(root.glob("L[0-9][0-9]_*/lesson.json")):
        rec = json.loads(lj.read_text(encoding="utf-8"))
        if rec.get("caption_cues") and not force:
            continue
        if rec.get("caption_source") == "whisper" and not force:
            continue
        out.append(lj.parent)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", help="course root (Input/udemy/<slug>) or a single module dir")
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--compute-type", default=None)
    ap.add_argument("--language", default="en")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="re-transcribe even where a track already exists")
    a = ap.parse_args()

    root = Path(a.root)
    gaps = find_gaps(root, a.force)
    todo, hopeless = [], []
    for d in gaps:
        (todo if (d / "lesson.mp4").exists() else hopeless).append(d)

    for d in hopeless:
        rec = json.loads((d / "lesson.json").read_text(encoding="utf-8"))
        print(f"  ! {d.name}: no captions and no video "
              f"({'DRM' if rec.get('drmed') else 'no stream'}) — nothing to do",
              file=sys.stderr)

    if not todo:
        print(f"No caption gaps with video under {root}"
              + (f" ({len(hopeless)} unfixable)" if hopeless else ""))
        return 0

    print(f"{len(todo)} lecture(s) to transcribe"
          + (f", {len(hopeless)} unfixable" if hopeless else ""))
    for d in todo:
        print(f"  - {d.parent.name}/{d.name}")
    if a.dry_run:
        return 0

    from faster_whisper import WhisperModel

    device = a.device
    compute = a.compute_type
    if device == "auto":
        try:
            import ctranslate2
            device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
        except Exception:                                            # noqa: BLE001
            device = "cpu"
    if compute is None:
        compute = "float16" if device == "cuda" else "int8"
    print(f"\nfaster-whisper {a.model} on {device} ({compute})")
    model = WhisperModel(a.model, device=device, compute_type=compute)

    for d in todo:
        mp4 = d / "lesson.mp4"
        segments, info = model.transcribe(
            str(mp4), language=a.language, task="transcribe",
            vad_filter=True, beam_size=5)
        segs = [{"start": s.start, "end": s.end, "text": s.text} for s in segments]
        write_tracks(d, segs)

        lj = d / "lesson.json"
        rec = json.loads(lj.read_text(encoding="utf-8"))
        rec["caption_source"] = "whisper"
        rec["caption_cues"] = len(segs)
        rec["caption_end_s"] = round(segs[-1]["end"], 2) if segs else 0.0
        rec["whisper"] = {"model": a.model, "device": device,
                          "compute_type": compute, "language": info.language}
        lj.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")

        words = sum(len(s["text"].split()) for s in segs)
        print(f"  + {d.name[:52]:<54} {len(segs):>4} cues  {words:>5} words")
    return 0


if __name__ == "__main__":
    sys.exit(main())
