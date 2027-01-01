#!/usr/bin/env python3
"""
Machine-transcribe the spans of a Skilljar module that the publisher's own caption
track does not cover, and write them as `lesson_gapfill.srt` beside `lesson.srt`.

Why this exists
---------------
The whole point of the skilljar-course pipeline is that it never machine-transcribes:
the publisher ships a human English caption track, so Whisper's mangling of
identifiers never enters the document. That holds right up until the publisher's
track is *missing or truncated*, which is not rare. In the "Tool use" module of
Claude with Amazon Bedrock, three of twelve lessons were defective:

    L04 Handling tool use responses   no caption track at all      11:45
    L05 Running tool functions        stops at 9:30 of 11:24        1:54
    L12 The text editor tool          stops at 8:33 of 11:23        2:50

That is 16:29 of 1:24:19 -- a fifth of the module -- and the JW manifest confirms
the defect is upstream (L04 publishes only a thumbnail strip; the L05/L12 English
SRTs end mid-sentence on a fresh fetch). Marking that much narration as an
unrecoverable gap throws away most of two lessons.

So: fill *only* the uncovered tail, from the native 1x audio that was downloaded
anyway, and keep it in a separate file so the two sources never blur. The document
header declares the machine-transcribed spans, and `skilljar_build_transcript.py`
tags every segment with `src` ("captions" or "whisper") so the editorial pass can
attribute them.

Scope rule: a lesson's gap-fill starts at the last publisher cue end and runs to the
end of the video. Publisher cues are never overwritten or re-timed.

Usage
-----
    .venv/Scripts/python.exe scripts/skilljar_gapfill.py <module_dir>            # auto-detect
    .venv/Scripts/python.exe scripts/skilljar_gapfill.py <module_dir> --lesson L04 --lesson L12
    .venv/Scripts/python.exe scripts/skilljar_gapfill.py <module_dir> --model large-v3 --device cpu

Requires `lesson.mp4` to still be present (i.e. run before Phase 5 cleanup).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

# More than this much uncaptioned tail is narration worth recovering. Matches the
# threshold skilljar_build_transcript.py uses to flag a gap in the first place.
GAP_FLOOR_S = 20.0

# Whisper decides punctuation partly from the style of its conditioning text, and on
# a screencast of someone narrating while typing it can settle into an unpunctuated
# register and stay there. The L12 span of the Tool use module came back at 1.16
# sentence marks per 100 words -- below the floor skilljar_build_transcript.py treats
# as "unpunctuated" -- which collapses the prose into unreadable run-ons. Seeding a
# punctuated prompt took the identical audio to 6.71, inside the 4-7 house norm, with
# no other change. VAD stays off: it drops words during the long silent typing pauses
# this material is full of.
PUNCTUATED_PROMPT = (
    "The following is a punctuated transcript of a software tutorial. "
    "It uses full stops, commas, and capital letters."
)

CUE_RE = re.compile(
    r"(?P<h1>\d{1,2}):(?P<m1>\d{2}):(?P<s1>\d{2})[,.](?P<ms1>\d{1,3})"
    r"\s*-->\s*"
    r"(?P<h2>\d{1,2}):(?P<m2>\d{2}):(?P<s2>\d{2})[,.](?P<ms2>\d{1,3})"
    r"(?P<text>(?:\n(?!\n)[^\n]*)+)"
)


def last_cue_end(srt: Path) -> float:
    """End time of the final complete cue, in seconds. 0.0 when there is no track."""
    if not srt.exists():
        return 0.0
    text = srt.read_text(encoding="utf-8-sig")
    end = 0.0
    for m in CUE_RE.finditer(text):
        end = max(end, int(m["h2"]) * 3600 + int(m["m2"]) * 60 + int(m["s2"])
                  + int(m["ms2"].ljust(3, "0")) / 1000)
    return end


def srt_time(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):06.3f}".replace(".", ",")


def duration_of(lesson_dir: Path) -> float:
    probe = lesson_dir / "ffprobe.json"
    if probe.exists():
        meta = json.loads(probe.read_text(encoding="utf-8"))
        if meta.get("duration"):
            return float(meta["duration"])
    mp4 = lesson_dir / "lesson.mp4"
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(mp4)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def extract_audio(mp4: Path, start_s: float, dest: Path) -> None:
    """16 kHz mono WAV of everything from start_s onward. Native 1x -- no atempo."""
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y",
         "-ss", f"{start_s:.3f}", "-i", str(mp4),
         "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dest)],
        check=True)


def load_model(size: str, device: str):
    from faster_whisper import WhisperModel
    attempts = ([(device, "int8")] if device == "cpu"
                else [("cuda", "float16"), ("cpu", "int8")])
    last = None
    for dev, ct in attempts:
        try:
            return WhisperModel(size, device=dev, compute_type=ct), dev, ct
        except Exception as e:                                    # noqa: BLE001
            print(f"  (device={dev} compute={ct} unavailable: {e})", file=sys.stderr)
            last = e
    raise SystemExit(f"Could not load Whisper model {size!r}: {last}")


def lesson_dirs(module_dir: Path) -> list[Path]:
    return sorted(d for d in module_dir.iterdir()
                  if d.is_dir() and re.match(r"L\d{2}_", d.name))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("module_dir", type=Path)
    ap.add_argument("--lesson", action="append", default=[],
                    help="Lesson prefix (L04) or id. Repeatable. Default: auto-detect.")
    ap.add_argument("--model", default="large-v3",
                    help="faster-whisper model. Default large-v3 (turbo cannot be "
                         "trusted for this; see memory note).")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--language", default="en")
    ap.add_argument("--initial-prompt", default=PUNCTUATED_PROMPT,
                    help="Conditioning text. The default seeds punctuation; see the "
                         "PUNCTUATED_PROMPT note. Pass '' to disable.")
    ap.add_argument("--force", action="store_true",
                    help="Re-transcribe even if lesson_gapfill.srt already exists.")
    args = ap.parse_args()

    mod = args.module_dir
    if not mod.is_dir():
        raise SystemExit(f"Not a directory: {mod}")

    todo = []
    for d in lesson_dirs(mod):
        if args.lesson and not any(d.name.startswith(k) or k in d.name
                                   for k in args.lesson):
            continue
        mp4 = d / "lesson.mp4"
        if not mp4.exists():
            print(f"  - {d.name}: no lesson.mp4 (already cleaned up?), skipped")
            continue
        dur = duration_of(d)
        start = last_cue_end(d / "lesson.srt")
        gap = dur - start
        if not args.lesson and gap <= GAP_FLOOR_S:
            continue
        todo.append({"dir": d, "mp4": mp4, "start": start, "dur": dur, "gap": gap})

    if not todo:
        print("No uncaptioned spans above the floor. Nothing to do.")
        return 0

    print(f"Gap-filling {len(todo)} lesson(s) in {mod.name}:")
    for t in todo:
        print(f"  {t['dir'].name}: captions end {t['start']:.1f}s of {t['dur']:.1f}s "
              f"-> transcribing {t['gap']:.1f}s")

    model, dev, ct = load_model(args.model, args.device)
    print(f"Model {args.model} ready (device={dev}, compute={ct}).", flush=True)

    report = []
    for t in todo:
        out_srt = t["dir"] / "lesson_gapfill.srt"
        if out_srt.exists() and not args.force:
            print(f"  = {t['dir'].name}: lesson_gapfill.srt exists, skipped")
            continue
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "slice.wav"
            extract_audio(t["mp4"], t["start"], wav)
            segs, _info = model.transcribe(
                str(wav), language=args.language, task="transcribe",
                vad_filter=False, beam_size=5,
                initial_prompt=args.initial_prompt,
            )
            blocks, n, words = [], 0, 0
            for s in segs:
                body = s.text.strip()
                if not body:
                    continue
                n += 1
                words += len(body.split())
                blocks.append(f"{n}\n{srt_time(t['start'] + s.start)} --> "
                              f"{srt_time(t['start'] + s.end)}\n{body}\n")
        out_srt.write_text("\n".join(blocks) + "\n", encoding="utf-8")
        print(f"  + {t['dir'].name}: {n} cues, {words:,} words -> {out_srt.name}",
              flush=True)
        report.append({"dir": t["dir"].name, "from_s": round(t["start"], 2),
                       "to_s": round(t["dur"], 2), "cues": n, "words": words,
                       "model": args.model})

    (mod / "gapfill.json").write_text(
        json.dumps({"model": args.model, "device": dev, "lessons": report},
                   indent=2), encoding="utf-8")
    print(f"\ngapfill.json written ({len(report)} lesson(s) filled).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
