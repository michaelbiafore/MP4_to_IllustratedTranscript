#!/usr/bin/env python3
"""Recover session time from a screen-capture of a video player, by OCRing its timecode.

An EaseUS capture of a Zoom cloud recording played at 2x shows the player's own
"MM:SS / H:MM:SS" readout in the chrome at the bottom left. Reading that directly beats
assuming a constant speed-up: it survives pauses, seeks and the dead air before playback
starts, and it gives the exact session clock every transcript cue is keyed to.

Samples the MP4 every --step seconds, crops the timecode box, OCRs it with the tesseract
binary, and writes {mp4_seconds: session_seconds} plus a fitted linear model.

Usage:
    python scripts/player_timecode_map.py <mp4> --out Input/<slug>_timecode.json
                                          [--step 30] [--box 95,1015,430,1075]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

TC_RE = re.compile(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*/\s*(\d{1,2}):(\d{2})(?::(\d{2}))?")


def hms(a, b, c):
    """('1','02','03') -> 3723 ; ('59','59',None) -> 3599"""
    if c is None:
        return int(a) * 60 + int(b)
    return int(a) * 3600 + int(b) * 60 + int(c)


def ocr(png: Path) -> str:
    r = subprocess.run(
        ["tesseract", str(png), "stdout", "--psm", "7",
         "-c", "tessedit_char_whitelist=0123456789:/ "],
        capture_output=True, text=True)
    return r.stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--step", type=float, default=30.0)
    ap.add_argument("--duration", type=float)
    ap.add_argument("--box", default="95,1015,430,1075",
                    help="left,top,right,bottom of the timecode readout in a 1920x1080 frame")
    a = ap.parse_args()

    if a.duration is None:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "csv=p=0", a.mp4], capture_output=True, text=True)
        a.duration = float(r.stdout.strip())
    x0, y0, x1, y1 = (int(v) for v in a.box.split(","))

    hits: dict[float, int] = {}
    total_seen: list[int] = []
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "tc.png"
        t = 0.0
        while t < a.duration:
            subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.2f}", "-i", a.mp4,
                 "-frames:v", "1", "-vf",
                 f"crop={x1-x0}:{y1-y0}:{x0}:{y0},scale=iw*3:ih*3,format=gray,negate",
                 "-y", str(png)], check=False)
            if png.exists():
                m = TC_RE.search(ocr(png))
                if m:
                    cur = hms(m.group(1), m.group(2), m.group(3))
                    tot = hms(m.group(4), m.group(5), m.group(6))
                    hits[round(t, 2)] = cur
                    total_seen.append(tot)
            t += a.step

    if not hits:
        print("!! no timecode read - is the player chrome visible? check --box")
        return 1

    xs = np.array(sorted(hits))
    ys = np.array([hits[x] for x in xs], dtype=float)
    # drop OCR outliers against a robust first-pass line before fitting
    slope0 = np.median(np.diff(ys) / np.diff(xs)) if len(xs) > 2 else 2.0
    resid = ys - (slope0 * xs + np.median(ys - slope0 * xs))
    keep = np.abs(resid) < 20
    slope, intercept = np.polyfit(xs[keep], ys[keep], 1)
    pred = slope * xs[keep] + intercept
    err = np.abs(ys[keep] - pred)

    out = {
        "mp4": a.mp4,
        "samples": {str(k): v for k, v in sorted(hits.items())},
        "n_samples": len(hits), "n_used": int(keep.sum()),
        "speedup": round(float(slope), 5),
        "offset_s": round(float(intercept), 2),
        "max_abs_err_s": round(float(err.max()), 2),
        "median_abs_err_s": round(float(np.median(err)), 2),
        "player_total_s": int(np.median(total_seen)) if total_seen else None,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"read {out['n_samples']} timecodes ({out['n_used']} used)")
    print(f"session_s = {out['speedup']} * mp4_s + {out['offset_s']}")
    print(f"fit error: median {out['median_abs_err_s']}s, max {out['max_abs_err_s']}s")
    print(f"player reports total {out['player_total_s']}s")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
