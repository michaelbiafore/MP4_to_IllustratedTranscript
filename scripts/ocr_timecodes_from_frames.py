#!/usr/bin/env python3
"""OCR the player timecode out of every already-extracted frame.

Cheaper and denser than re-seeking the MP4: the frames are on disk anyway, so crop the
"MM:SS / H:MM:SS" readout from each and read it with tesseract. The player chrome
auto-hides, so most frames yield nothing; the ones that do give exact (mp4 -> session)
anchors, enough to fit the playback rate and to spot a pause (a run where the session
clock stalls while mp4 time advances).

Usage:
    python scripts/ocr_timecodes_from_frames.py <frames_dir> --out <map.json>
        [--interval 5] [--box 95,1015,430,1075] [--workers 8]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

TC_RE = re.compile(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*/\s*(\d{1,2}):(\d{2})(?::(\d{2}))?")


def hms(a, b, c):
    return int(a) * 60 + int(b) if c is None else int(a) * 3600 + int(b) * 60 + int(c)


def read_one(args):
    path, box, tmpdir = args
    x0, y0, x1, y1 = box
    im = Image.open(path).crop((x0, y0, x1, y1)).convert("L")
    im = im.resize((im.width * 3, im.height * 3), Image.LANCZOS)
    im = Image.eval(im, lambda p: 255 - p)          # chrome is light-on-dark
    png = Path(tmpdir) / (path.stem + ".png")
    im.save(png)
    r = subprocess.run(["tesseract", str(png), "stdout", "--psm", "7",
                        "-c", "tessedit_char_whitelist=0123456789:/ "],
                       capture_output=True, text=True)
    png.unlink(missing_ok=True)
    m = TC_RE.search(r.stdout)
    if not m:
        return path.name, None, None
    return (path.name, hms(m.group(1), m.group(2), m.group(3)),
            hms(m.group(4), m.group(5), m.group(6)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--box", default="95,1015,430,1075")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()

    box = tuple(int(v) for v in a.box.split(","))
    files = sorted(Path(a.frames).glob("*.jpg"))
    with tempfile.TemporaryDirectory() as td:
        with ThreadPoolExecutor(a.workers) as ex:
            results = list(ex.map(read_one, [(f, box, td) for f in files]))

    anchors = {}
    totals = []
    for i, (name, cur, tot) in enumerate(results):
        if cur is None:
            continue
        anchors[round(i * a.interval, 2)] = cur
        totals.append(tot)

    if not anchors:
        print("!! no timecode read from any frame")
        return 1

    xs = np.array(sorted(anchors), dtype=float)
    ys = np.array([anchors[x] for x in xs], dtype=float)
    slope0 = np.median(np.diff(ys) / np.maximum(np.diff(xs), 1e-6))
    resid = ys - (slope0 * xs + np.median(ys - slope0 * xs))
    keep = np.abs(resid) < 15
    slope, intercept = np.polyfit(xs[keep], ys[keep], 1)
    err = np.abs(ys[keep] - (slope * xs[keep] + intercept))

    a.out.write_text(json.dumps({
        "frames": str(a.frames), "interval_s": a.interval,
        "n_frames": len(files), "n_read": len(anchors), "n_used": int(keep.sum()),
        "speedup": round(float(slope), 5), "offset_s": round(float(intercept), 2),
        "median_abs_err_s": round(float(np.median(err)), 2),
        "max_abs_err_s": round(float(err.max()), 2),
        "player_total_s": int(np.median(totals)),
        "first_anchor_mp4_s": float(xs[0]), "last_anchor_mp4_s": float(xs[-1]),
        "anchors": {str(k): int(v) for k, v in sorted(anchors.items())},
    }, indent=2), encoding="utf-8")

    print(f"timecode read from {len(anchors)}/{len(files)} frames "
          f"(mp4 {xs[0]:.0f}s .. {xs[-1]:.0f}s)")
    print(f"session_s = {slope:.5f} * mp4_s + {intercept:.2f}  "
          f"(median err {np.median(err):.2f}s, max {err.max():.2f}s)")
    print(f"player total {int(np.median(totals))}s; wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
