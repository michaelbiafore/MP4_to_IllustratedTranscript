#!/usr/bin/env python3
"""Pull full-res frames from the Stella Liu Zoom recording, cropped to the shared window.

The Zoom share pane is fixed at (72, 384) 3040x1680 in the 3840x2160 capture, but the
shared window inside it changes size during the session (a small centred window early on,
near-full-pane later). So after cropping the pane we trim the uniform dark letterbox on
every side, which lands on the actual shared window regardless of era.

Usage: python _stella_pull.py <out_dir> <sec> [<sec> ...]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SRC = r"C:/Users/biafo/Videos/EaseUS RecExperts/Stella_Liu_20261113_140101.mp4"
PANE = (72, 384, 3040, 1680)  # x, y, w, h


def trim_dark(im, thresh=40, frac=0.02):
    """Trim rows/cols that are almost entirely dark (the Zoom letterbox)."""
    a = np.asarray(im.convert("L")).astype(np.float32)
    bright = a > thresh
    rows = bright.mean(1) > frac
    cols = bright.mean(0) > frac
    if not rows.any() or not cols.any():
        return im
    y0, y1 = np.argmax(rows), len(rows) - np.argmax(rows[::-1])
    x0, x1 = np.argmax(cols), len(cols) - np.argmax(cols[::-1])
    return im.crop((int(x0), int(y0), int(x1), int(y1)))


def pull(sec, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / f"_raw_{sec}.png"
    x, y, w, h = PANE
    subprocess.run(
        ["ffmpeg", "-ss", str(sec), "-i", SRC, "-frames:v", "1",
         "-vf", f"crop={w}:{h}:{x}:{y}", str(tmp), "-y", "-loglevel", "error"],
        check=True,
    )
    im = trim_dark(Image.open(tmp).convert("RGB"))
    dst = out_dir / f"f_{sec:04d}.jpg"
    im.save(dst, quality=92)
    tmp.unlink()
    print(f"{dst}  {im.width}x{im.height}")


if __name__ == "__main__":
    out = sys.argv[1]
    for s in sys.argv[2:]:
        pull(int(s), out)
